import { Suspense } from "react";
import CommandCenter from "@/components/CommandCenter";

export default function Page() {
  return (
    <Suspense fallback={<p className="text-muted">Loading dashboard</p>}>
      <CommandCenter />
    </Suspense>
  );
}
