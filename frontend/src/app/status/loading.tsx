import { BrandedLoader } from "@/components/ui/Skeleton";

export default function StatusLoading() {
  return <BrandedLoader label="Checking backend, database, and RAG subsystem health…" />;
}
