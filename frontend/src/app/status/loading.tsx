import { PageLoader } from "@/components/ui/PageLoader";

export default function StatusLoading() {
  return <PageLoader label="Checking backend, database, and RAG subsystem health…" />;
}
