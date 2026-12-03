import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Calendar, MapPin, Plus, Search, Users } from "lucide-react";
import { AppShell } from "../components/AppShell";
import { Button, Card, SectionHeader, Tag } from "../components/ui";
import { ACTIVITY_TYPE_LABELS, api, resolveMediaUrl } from "../lib/api";
import type { ActivityPostOut } from "../types/api";

export function FriendsFeedPage() {
  const [activityType, setActivityType] = useState("all");
  const [formatPref, setFormatPref] = useState("all");
  const [locationQuery, setLocationQuery] = useState("");
  const [searchQuery, setSearchQuery] = useState("");

  const queryString = new URLSearchParams({
    ...(activityType !== "all" ? { activity_type: activityType } : {}),
    ...(formatPref !== "all" ? { format_preference: formatPref } : {}),
    ...(locationQuery.trim() ? { location: locationQuery.trim() } : {}),
    ...(searchQuery.trim() ? { q: searchQuery.trim() } : {}),
  }).toString();

  const { data: activities = [], isLoading } = useQuery({
    queryKey: ["friends", "activities", queryString],
    queryFn: () => api.get<ActivityPostOut[]>(`/friends/activities${queryString ? `?${queryString}` : ""}`),
  });

  return (
    <AppShell>
      <div className="space-y-8">
        <SectionHeader
          eyebrow="Community & Activities • Separate from dating"
          eyebrowTone="sage"
          title="Community activity board"
          subtitle="Friendship-first meetups around shared hobbies. Joining activities here stays completely separate from dating."
          action={
            <Link to="/friends/new">
              <Button variant="sage">
                <Plus className="w-4 h-4" />
                Host an Activity
              </Button>
            </Link>
          }
        />

        {/* Community Filter Strip */}
        <Card className="p-4 grid sm:grid-cols-4 gap-3 bg-surface">
          <div className="relative">
            <Search className="w-4 h-4 text-muted absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search meetups..."
              className="w-full rounded-control border border-border bg-canvas pl-9 pr-3 py-2 text-[13px] text-ink"
            />
          </div>

          <input
            type="text"
            value={locationQuery}
            onChange={(e) => setLocationQuery(e.target.value)}
            placeholder="Area (e.g. Mylapore, Velachery)"
            className="w-full rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
          />

          <select
            value={activityType}
            onChange={(e) => setActivityType(e.target.value)}
            className="rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
          >
            <option value="all">All activities</option>
            {Object.entries(ACTIVITY_TYPE_LABELS).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>

          <select
            value={formatPref}
            onChange={(e) => setFormatPref(e.target.value)}
            className="rounded-control border border-border bg-canvas px-3 py-2 text-[13px] text-ink"
          >
            <option value="all">Group & 1-on-1</option>
            <option value="group">Group meetup</option>
            <option value="one_to_one">1-on-1 buddy</option>
          </select>
        </Card>

        {isLoading ? (
          <div className="grid sm:grid-cols-2 gap-5">
            {[1, 2, 3, 4].map((n) => (
              <div key={n} className="rounded-card bg-surface border border-border p-6 animate-pulse h-56" />
            ))}
          </div>
        ) : activities.length === 0 ? (
          <Card className="p-10 text-center space-y-3">
            <Users className="w-7 h-7 text-sage mx-auto" />
            <h2 className="font-serif text-2xl text-ink">No matching community events</h2>
            <p className="text-[15px] text-muted-strong">
              Try clearing a filter or host a new weekend meetup nearby.
            </p>
          </Card>
        ) : (
          <div className="grid sm:grid-cols-2 gap-5">
            {activities.map((post) => {
              const eventDate = new Date(post.event_time);
              const spotsLeft = Math.max(0, post.max_participants - post.current_participants_count);

              return (
                <Link
                  key={post.id}
                  to={`/friends/${post.id}`}
                  className="rounded-card bg-surface border border-border p-5 sm:p-6 transition-all duration-200 ease-editorial hover:border-sage hover:shadow-subtle flex flex-col justify-between space-y-5"
                >
                  <div className="space-y-3.5">
                    <div className="flex items-start justify-between gap-3">
                      <Tag tone="sage">
                        {ACTIVITY_TYPE_LABELS[post.activity_type] || post.activity_type}
                      </Tag>
                      <div className="text-right">
                        <span className="text-xs font-medium text-muted-strong">
                          {post.format_preference === "one_to_one" ? "1-on-1" : "Group"} •{" "}
                          {post.current_participants_count}/{post.max_participants} going
                        </span>
                        <p className="text-[11px] text-sage font-medium">
                          {spotsLeft > 0 ? `${spotsLeft} spot${spotsLeft > 1 ? "s" : ""} open` : "Full"}
                        </p>
                      </div>
                    </div>

                    <div>
                      <h2 className="font-serif text-[22px] leading-snug text-ink">{post.title}</h2>
                      <p className="text-[14px] text-muted-strong mt-2 line-clamp-2 leading-relaxed">
                        {post.description}
                      </p>
                    </div>
                  </div>

                  <div className="pt-4 border-t border-border space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 text-[13px] text-muted-strong">
                      <span className="inline-flex items-center gap-1.5">
                        <MapPin className="w-3.5 h-3.5 text-sage" />
                        {post.location}
                      </span>
                      <span className="inline-flex items-center gap-1.5">
                        <Calendar className="w-3.5 h-3.5 text-sage" />
                        {eventDate.toLocaleDateString([], { weekday: "short", month: "short", day: "numeric" })}
                        {" • "}
                        {eventDate.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2.5">
                        {post.creator.avatar_url ? (
                          <img
                            src={resolveMediaUrl(post.creator.avatar_url)}
                            alt={post.creator.display_name}
                            className="w-7 h-7 rounded-control object-cover border border-border"
                          />
                        ) : (
                          <div className="w-7 h-7 rounded-control bg-sage-soft flex items-center justify-center text-xs font-medium text-success">
                            {post.creator.display_name[0]}
                          </div>
                        )}
                        <span className="text-[13px] font-medium text-ink">
                          Hosted by {post.creator.display_name}
                        </span>
                      </div>

                      {post.my_participation_status && (
                        <Tag tone={post.my_participation_status === "accepted" ? "success" : "default"}>
                          <span className="capitalize">{post.my_participation_status}</span>
                        </Tag>
                      )}
                    </div>
                  </div>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </AppShell>
  );
}
