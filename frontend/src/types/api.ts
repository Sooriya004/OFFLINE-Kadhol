export interface UserSummary {
  id: string;
  email: string;
  age_verified_18_plus: boolean;
  onboarding_completed: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: UserSummary;
}

export interface InterestOut {
  id: string;
  name: string;
  category: string;
}

export interface ProfilePhotoOut {
  id: string;
  url: string;
  caption?: string | null;
  display_order: number;
}

export interface ProfilePromptOut {
  id: string;
  question: string;
  answer: string;
  display_order: number;
}

export interface ProfilePublicOut {
  user_id: string;
  display_name: string;
  age: number;
  bio: string;
  gender: string;
  pronouns?: string | null;
  interested_in: string;
  location: string;
  hometown?: string | null;
  height_cm?: number | null;
  education_level?: string | null;
  languages?: string | null;
  drinking?: string | null;
  smoking?: string | null;
  exercise?: string | null;
  pets?: string | null;
  family_plans?: string | null;
  approximate_distance_km?: number | null;
  location_sharing_consent: boolean;
  relationship_intention: string;
  occupation_or_college?: string | null;
  photos: ProfilePhotoOut[];
  prompts: ProfilePromptOut[];
  interests: InterestOut[];
  compatibility_reasons?: string[];
}

export interface MeProfileOut extends ProfilePublicOut {
  date_of_birth: string;
  preferred_age_min: number;
  preferred_age_max: number;
  preferred_max_distance_km: number;
  onboarding_completed: boolean;
  updated_at: string;
}

export interface LikeOut {
  id: string;
  sender_id: string;
  receiver_id: string;
  target_type: "prompt" | "photo" | "profile";
  target_id?: string | null;
  target_preview?: string | null;
  comment: string;
  status: "pending" | "accepted" | "declined";
  created_at: string;
}

export interface IncomingLikeOut {
  like: LikeOut;
  sender_profile: ProfilePublicOut;
}

export interface LikeRespondResponse {
  like: LikeOut;
  match?: {
    id: string;
    user1_id: string;
    user2_id: string;
    status: string;
    created_at: string;
  } | null;
  conversation?: {
    id: string;
    match_id: string;
    status: string;
    created_at: string;
  } | null;
  conversation_notice?: string | null;
}

export interface SlotStatusOut {
  occupied_slots: number;
  max_slots: number;
  active_count: number;
  paused_count: number;
  remaining_slots: number;
  is_full: boolean;
  explanation: string;
}

export interface MatchDetailOut {
  id: string;
  status: string;
  created_at: string;
  other_user: ProfilePublicOut;
  origin_comment?: string | null;
  origin_target_preview?: string | null;
  conversation_id?: string | null;
  conversation_status?: string | null;
}

export interface MessageOut {
  id: string;
  conversation_id: string;
  sender_id: string;
  content: string;
  message_type: "text" | "date_plan_card" | "system";
  created_at: string;
  read_at?: string | null;
}

export interface ConversationOut {
  id: string;
  match_id: string;
  status: "active" | "paused" | "closed";
  paused_by?: string | null;
  close_requested_by?: string | null;
  closed_reason?: string | null;
  created_at: string;
  updated_at: string;
  closed_at?: string | null;
  other_user: ProfilePublicOut;
  last_message?: MessageOut | null;
  unread_count: number;
  origin_comment?: string | null;
  both_location_consented: boolean;
}

export interface ConversationsListResponse {
  slot_status: SlotStatusOut;
  conversations: ConversationOut[];
  ready_matches: MatchDetailOut[];
}

export interface ItineraryStop {
  order: number;
  time_slot: string;
  category: string;
  venue_id: string;
  venue_name: string;
  address: string;
  neighborhood: string;
  maps_url: string;
  opening_hours: string;
  estimated_cost_inr: number;
  travel_from_previous: string;
  why_recommended: string;
  verified_source: string;
  photo_url?: string | null;
}

export interface DateItinerary {
  title: string;
  summary: string;
  data_source: "google_places" | "openstreetmap" | "demo_curated";
  planner_mode: "gemini" | "openai" | "demo_rule_based";
  is_demo_mode: boolean;
  demo_notice?: string | null;
  meeting_area: string;
  person_a_travel: string;
  person_b_travel: string;
  total_estimated_cost_inr: number;
  within_budget: boolean;
  booking_notice: string;
  stops: ItineraryStop[];
}

export interface DatePlanVoteOut {
  user_id: string;
  display_name: string;
  decision: "approved" | "request_changes";
  note?: string | null;
  updated_at: string;
}

export interface DatePlanOut {
  id: string;
  conversation_id: string;
  proposed_by: string;
  budget: number;
  preferred_date: string;
  preferences: Record<string, unknown>;
  itinerary: DateItinerary;
  status: "proposed" | "approved" | "revision_requested" | "superseded";
  version: number;
  votes: DatePlanVoteOut[];
  created_at: string;
  updated_at: string;
}

export interface ActivityCreatorOut {
  user_id: string;
  display_name: string;
  age: number;
  location: string;
  occupation_or_college?: string | null;
  avatar_url?: string | null;
}

export interface ActivityParticipantOut {
  id: string;
  user_id: string;
  display_name: string;
  location: string;
  avatar_url?: string | null;
  status: "pending" | "accepted" | "rejected" | "left";
  intro_note?: string | null;
  created_at: string;
}

export interface ActivityPostOut {
  id: string;
  creator: ActivityCreatorOut;
  title: string;
  description: string;
  activity_type: string;
  location: string;
  event_time: string;
  max_participants: number;
  current_participants_count: number;
  format_preference: "group" | "one_to_one";
  visibility: string;
  status: "open" | "full" | "cancelled" | "completed";
  my_participation_status?: string | null;
  participants: ActivityParticipantOut[];
  created_at: string;
}

export interface DailyNoteQuotaOut {
  used_today: number;
  daily_limit: number;
  remaining_today: number;
  resets_note: string;
}

export interface InterviewMessage {
  role: "assistant" | "user";
  content: string;
  created_at: string;
}

export interface AIInterviewOut {
  id: string;
  status: "in_progress" | "completed";
  turn_count: number;
  transcript: InterviewMessage[];
  summary_narrative?: string | null;
  extracted_traits: Record<string, unknown>;
  updated_at: string;
}

export interface WeeklyAIMatchOut {
  id: string;
  matched_user: ProfilePublicOut;
  compatibility_score: number;
  frequency_headline: string;
  reasons: string[];
  status: string;
  created_at: string;
  next_eligible_at: string;
}

export interface AIMatchDashboardOut {
  interview?: AIInterviewOut | null;
  latest_match?: WeeklyAIMatchOut | null;
  is_eligible_for_free_match: boolean;
  next_free_match_at?: string | null;
  days_remaining: number;
}

export interface BlockedUserOut {
  user_id: string;
  display_name: string;
  location: string;
  blocked_at: string;
}

export interface ReportOut {
  id: string;
  reported_user_id: string;
  context_type: string;
  reason: string;
  status: string;
  created_at: string;
}
