import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, ShieldAlert, ShieldBan, UserCheck } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { Button, Card, SectionHeader, Tag } from "../components/ui";
import { api } from "../lib/api";
import type { BlockedUserOut, ReportOut } from "../types/api";

export function SafetyPage() {
  const queryClient = useQueryClient();

  const { data: blocks = [] } = useQuery({
    queryKey: ["safety", "blocks"],
    queryFn: () => api.get<BlockedUserOut[]>("/safety/blocks"),
  });

  const { data: reports = [] } = useQuery({
    queryKey: ["safety", "reports"],
    queryFn: () => api.get<ReportOut[]>("/safety/reports"),
  });

  const unblockMut = useMutation({
    mutationFn: (userId: string) => api.del(`/safety/blocks/${userId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["safety"] });
      queryClient.invalidateQueries({ queryKey: ["discovery"] });
    },
  });

  return (
    <AppShell>
      <div className="max-w-2xl mx-auto space-y-6">
        <SectionHeader
          eyebrow="Safety Center"
          eyebrowTone="sage"
          title="Safety, Blocking & Reporting"
          subtitle="You can report or block anyone directly from their profile, conversation, or activity post."
        />

        <Card className="bg-sage-soft border-sage/35 space-y-3">
          <h2 className="font-serif text-xl text-success flex items-center gap-2">
            <CheckCircle2 className="w-5 h-5" />
            Meeting Offline Safely
          </h2>
          <ul className="text-[14px] text-ink/90 space-y-2 list-disc pl-5 leading-relaxed">
            <li>Choose well-lit, public venues for first meetings (cafés, bookstores, galleries).</li>
            <li>Arrange your own commute and share live trip status with a trusted friend.</li>
            <li>Keep personal phone numbers or exact home addresses private until you feel ready.</li>
          </ul>
        </Card>

        <Card className="space-y-4">
          <h2 className="font-serif text-xl text-ink flex items-center gap-2">
            <ShieldBan className="w-5 h-5 text-terracotta" />
            Blocked Users ({blocks.length})
          </h2>
          {blocks.length === 0 ? (
            <p className="text-[13px] text-muted-strong">You haven&apos;t blocked anyone.</p>
          ) : (
            <div className="space-y-2.5">
              {blocks.map((b) => (
                <div
                  key={b.user_id}
                  className="rounded-control bg-canvas border border-border px-4 py-3 flex items-center justify-between"
                >
                  <div>
                    <div className="text-sm font-medium text-ink">{b.display_name}</div>
                    <div className="text-xs text-muted-strong">{b.location}</div>
                  </div>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => unblockMut.mutate(b.user_id)}
                  >
                    <UserCheck className="w-3.5 h-3.5" />
                    Unblock
                  </Button>
                </div>
              ))}
            </div>
          )}
        </Card>

        <Card className="space-y-4">
          <h2 className="font-serif text-xl text-ink flex items-center gap-2">
            <ShieldAlert className="w-5 h-5 text-terracotta" />
            Your Submitted Reports ({reports.length})
          </h2>
          {reports.length === 0 ? (
            <p className="text-[13px] text-muted-strong">No reports submitted.</p>
          ) : (
            <div className="space-y-2.5">
              {reports.map((r) => (
                <div
                  key={r.id}
                  className="rounded-control bg-canvas border border-border px-4 py-3 flex items-center justify-between text-[13px]"
                >
                  <div>
                    <div className="font-medium text-ink">{r.reason}</div>
                    <div className="text-muted-strong capitalize">
                      Context: {r.context_type} • {new Date(r.created_at).toLocaleDateString()}
                    </div>
                  </div>
                  <Tag>
                    <span className="capitalize">{r.status.replace("_", " ")}</span>
                  </Tag>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </AppShell>
  );
}
