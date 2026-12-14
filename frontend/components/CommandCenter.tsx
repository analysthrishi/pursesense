"use client";

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import BuzzValueScatter from "@/components/charts/BuzzValueScatter";
import SentimentTimeline from "@/components/charts/SentimentTimeline";
import EvidencePanel from "@/components/evidence/EvidencePanel";
import FilterBar from "@/components/filters/FilterBar";
import KpiCards from "@/components/kpi/KpiCards";
import { useApi } from "@/lib/api";
import { Filters, readFilters } from "@/lib/filters";
import { compact, dayClock } from "@/lib/format";
import type { Dashboard } from "@/lib/types";

const STALE_MS = 10 * 60 * 1000;

export default function CommandCenter() {
  const params = useSearchParams();
  const router = useRouter();
  const path = usePathname();
  const filters = readFilters(params);
  const { data, failed, loading } = useApi<Dashboard>(
    `/dashboard?team=${filters.team}&tone=${filters.tone}`);

  const change = (next: Partial<Filters>) => {
    const query = new URLSearchParams({ ...filters, ...next });
    router.replace(`${path}?${query}`, { scroll: false });
  };
  const stale = data?.updated_at && Date.now() - Date.parse(data.updated_at) > STALE_MS;

  return (
    <>
      <FilterBar filters={filters} onChange={change} />
      <p role="status" className={`text-xs ${failed || stale ? "text-gold" : "text-muted"}`}>
        {loading && "Loading"}
        {failed && "Could not reach the data service. Retrying every minute. "}
        {data?.updated_at
          && `${compact(data.comment_count)} comments | updated ${dayClock(data.updated_at)}`}
        {stale && " | data may be out of date"}
        {data && !data.updated_at && "Waiting for the first data"}
      </p>
      <KpiCards kpis={data?.kpis ?? null} />
      {filters.lens === "scatter" ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <div className="min-w-0 space-y-4 lg:col-span-2">
            <BuzzValueScatter players={data?.players ?? []} />
            <SentimentTimeline points={data?.timeline ?? []} tone={filters.tone} />
          </div>
          <EvidencePanel title="Evidence: most liked" comments={data?.top_liked ?? []} />
        </div>
      ) : (
        <>
          <EvidencePanel
            title={filters.lens === "liked" ? "Evidence: most liked" : "Evidence: most replied"}
            comments={(filters.lens === "liked" ? data?.top_liked : data?.top_replied) ?? []} />
          <SentimentTimeline points={data?.timeline ?? []} tone={filters.tone} />
        </>
      )}
    </>
  );
}
