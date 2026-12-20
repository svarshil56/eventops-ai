"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { getAuthHeaders, getAuthToken } from "@/lib/auth";
import { env } from "@/lib/env";

const ALLOWED_EXTENSIONS = [".pdf", ".txt", ".md"];
const MAX_FILE_SIZE_BYTES = 25 * 1024 * 1024; // 25 MB
const MAX_CONCURRENT = 2;

export type UploadItemStatus =
  | "queued"
  | "uploading"
  | "extracting"
  | "chunking"
  | "indexing"
  | "completed"
  | "failed"
  | "cancelled";

export interface UploadItem {
  id: string;
  file: File;
  fileKey: string;
  filename: string;
  fileSize: number;
  progress: number; // Real XHR upload progress (0..100)
  status: UploadItemStatus;
  jobId?: string;
  chunksCreated?: number;
  error?: string;
}

interface UploadManagerValue {
  items: UploadItem[];
  activeCount: number;
  enqueueFiles: (files: FileList | File[]) => void;
  cancelUpload: (id: string) => void;
  retryUpload: (id: string) => void;
  removeItem: (id: string) => void;
}

const UploadManagerContext = createContext<UploadManagerValue | null>(null);

function validateFile(file: File): string | null {
  const lower = file.name.toLowerCase();
  const validExt = ALLOWED_EXTENSIONS.some((ext) => lower.endsWith(ext));
  if (!validExt) {
    return `Unsupported format. Allowed: ${ALLOWED_EXTENSIONS.join(", ")}`;
  }
  if (file.size === 0) {
    return "File is empty.";
  }
  if (file.size > MAX_FILE_SIZE_BYTES) {
    return "File exceeds 25 MB size limit.";
  }
  return null;
}

export function UploadManagerProvider({ children }: { children: ReactNode }) {
  const [items, setItems] = useState<UploadItem[]>([]);
  const xhrMap = useRef<Map<string, XMLHttpRequest>>(new Map());
  const inFlightCount = useRef(0);

  const startNext = useCallback((current: UploadItem[]) => {
    const queued = current.filter((it) => it.status === "queued" && !xhrMap.current.has(it.id));
    for (const item of queued) {
      if (inFlightCount.current >= MAX_CONCURRENT) break;
      inFlightCount.current += 1;

      const xhr = new XMLHttpRequest();
      xhrMap.current.set(item.id, xhr);

      setItems((prev) =>
        prev.map((p) => (p.id === item.id ? { ...p, status: "uploading", progress: 0 } : p)),
      );

      xhr.open("POST", env.endpoints.ragUpload);
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable) {
          const pct = Math.round((event.loaded / event.total) * 100);
          setItems((prev) => prev.map((p) => (p.id === item.id ? { ...p, progress: pct } : p)));
        }
      };

      xhr.onload = () => {
        xhrMap.current.delete(item.id);
        inFlightCount.current = Math.max(0, inFlightCount.current - 1);
        if (xhr.status >= 200 && xhr.status < 300) {
          try {
            const job = JSON.parse(xhr.responseText) as { job_id: string; status: string };
            setItems((prev) =>
              prev.map((p) =>
                p.id === item.id
                  ? {
                      ...p,
                      progress: 100,
                      jobId: job.job_id,
                      status: (job.status as UploadItemStatus) || "queued",
                    }
                  : p,
              ),
            );
          } catch {
            setItems((prev) =>
              prev.map((p) =>
                p.id === item.id
                  ? { ...p, status: "failed", error: "Invalid server response." }
                  : p,
              ),
            );
          }
        } else {
          let detail = `Upload failed (${xhr.status}).`;
          try {
            const parsed = JSON.parse(xhr.responseText) as { detail?: string };
            if (parsed.detail) detail = parsed.detail;
          } catch {
            // Keep default HTTP error message.
          }
          setItems((prev) =>
            prev.map((p) => (p.id === item.id ? { ...p, status: "failed", error: detail } : p)),
          );
        }
      };

      xhr.onerror = () => {
        xhrMap.current.delete(item.id);
        inFlightCount.current = Math.max(0, inFlightCount.current - 1);
        setItems((prev) =>
          prev.map((p) =>
            p.id === item.id ? { ...p, status: "failed", error: "Network error during upload." } : p,
          ),
        );
      };

      xhr.onabort = () => {
        xhrMap.current.delete(item.id);
        inFlightCount.current = Math.max(0, inFlightCount.current - 1);
        setItems((prev) =>
          prev.map((p) => (p.id === item.id ? { ...p, status: "cancelled" } : p)),
        );
      };

      const form = new FormData();
      form.append("file", item.file);
      void getAuthToken().then((token) => {
        if (token) {
          xhr.setRequestHeader("Authorization", `Bearer ${token}`);
        }
        xhr.send(form);
      });
    }
  }, []);

  useEffect(() => {
    startNext(items);
  }, [items, startNext]);

  // Poll real backend processing stages for accepted jobs.
  useEffect(() => {
    const polling = items.filter(
      (it) =>
        it.jobId &&
        it.status !== "completed" &&
        it.status !== "failed" &&
        it.status !== "cancelled" &&
        it.status !== "uploading",
    );
    if (polling.length === 0) return;

    const timer = setInterval(() => {
      for (const item of polling) {
        if (!item.jobId) continue;
        void getAuthHeaders()
          .then((headers) =>
            fetch(env.endpoints.ragUploadStatus(item.jobId!), { cache: "no-store", headers }),
          )
          .then((res) => (res.ok ? res.json() : null))
          .then((job: { status: string; chunks_created?: number; error?: string } | null) => {
            if (!job) return;
            setItems((prev) =>
              prev.map((p) =>
                p.id === item.id
                  ? {
                      ...p,
                      status: job.status as UploadItemStatus,
                      chunksCreated: job.chunks_created,
                      error: job.error ?? undefined,
                    }
                  : p,
              ),
            );
          })
          .catch(() => {
            // Transient poll error; next tick will retry.
          });
      }
    }, 2000);
    return () => clearInterval(timer);
  }, [items]);

  const enqueueFiles = useCallback((files: FileList | File[]) => {
    const incoming = Array.from(files);
    if (incoming.length === 0) return;

    setItems((prev) => {
      const existingActiveKeys = new Set(
        prev
          .filter((p) => p.status !== "failed" && p.status !== "cancelled")
          .map((p) => p.fileKey),
      );
      const next: UploadItem[] = [];
      for (const file of incoming) {
        const fileKey = `${file.name}:${file.size}:${file.lastModified}`;
        if (existingActiveKeys.has(fileKey)) continue;
        existingActiveKeys.add(fileKey);

        const validationError = validateFile(file);
        next.push({
          id: `up-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
          file,
          fileKey,
          filename: file.name,
          fileSize: file.size,
          progress: 0,
          status: validationError ? "failed" : "queued",
          error: validationError ?? undefined,
        });
      }
      return [...next, ...prev];
    });
  }, []);

  const cancelUpload = useCallback((id: string) => {
    const xhr = xhrMap.current.get(id);
    if (xhr) {
      xhr.abort();
    } else {
      setItems((prev) => prev.map((p) => (p.id === id ? { ...p, status: "cancelled" } : p)));
    }
  }, []);

  const retryUpload = useCallback((id: string) => {
    setItems((prev) =>
      prev.map((p) =>
        p.id === id ? { ...p, status: "queued", progress: 0, error: undefined, jobId: undefined } : p,
      ),
    );
  }, []);

  const removeItem = useCallback((id: string) => {
    const xhr = xhrMap.current.get(id);
    if (xhr) xhr.abort();
    setItems((prev) => prev.filter((p) => p.id !== id));
  }, []);

  const activeCount = items.filter((it) =>
    ["queued", "uploading", "extracting", "chunking", "indexing"].includes(it.status),
  ).length;

  return (
    <UploadManagerContext.Provider
      value={{ items, activeCount, enqueueFiles, cancelUpload, retryUpload, removeItem }}
    >
      {children}
    </UploadManagerContext.Provider>
  );
}

export function useUploadManager(): UploadManagerValue {
  const ctx = useContext(UploadManagerContext);
  if (!ctx) {
    throw new Error("useUploadManager must be used within UploadManagerProvider.");
  }
  return ctx;
}
