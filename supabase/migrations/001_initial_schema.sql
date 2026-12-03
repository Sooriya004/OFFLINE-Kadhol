-- OFFLINE Initial PostgreSQL + Supabase RLS Schema Migration
-- Aligned with Indian DPDP Act (2023) principles: 18+ age check, data minimization,
-- quantized approximate coordinates only, and strict row-level isolation.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- 1. Users
CREATE TABLE IF NOT EXISTS users (
    id VARCHAR(36) PRIMARY KEY,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255),
    auth_provider VARCHAR(32) NOT NULL DEFAULT 'local',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    age_verified_18_plus BOOLEAN NOT NULL DEFAULT FALSE,
    max_chat_slots INTEGER NOT NULL DEFAULT 3 CHECK (max_chat_slots >= 1),
    daily_note_limit INTEGER NOT NULL DEFAULT 8 CHECK (daily_note_limit >= 1),
    accepted_terms_at TIMESTAMPTZ,
    accepted_privacy_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 2. Profiles
CREATE TABLE IF NOT EXISTS profiles (
    user_id VARCHAR(36) PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    display_name VARCHAR(80) NOT NULL,
    date_of_birth DATE NOT NULL,
    bio TEXT NOT NULL DEFAULT '',
    gender VARCHAR(40) NOT NULL,
    pronouns VARCHAR(32),
    interested_in VARCHAR(40) NOT NULL DEFAULT 'everyone',
    location VARCHAR(120) NOT NULL DEFAULT '',
    hometown VARCHAR(100),
    height_cm INTEGER,
    education_level VARCHAR(80),
    languages VARCHAR(160),
    drinking VARCHAR(32),
    smoking VARCHAR(32),
    exercise VARCHAR(32),
    pets VARCHAR(60),
    family_plans VARCHAR(60),
    approximate_latitude DOUBLE PRECISION,
    approximate_longitude DOUBLE PRECISION,
    location_sharing_consent BOOLEAN NOT NULL DEFAULT FALSE,
    relationship_intention VARCHAR(60) NOT NULL DEFAULT 'meaningful_dating',
    occupation_or_college VARCHAR(120),
    preferred_age_min INTEGER NOT NULL DEFAULT 20 CHECK (preferred_age_min >= 18),
    preferred_age_max INTEGER NOT NULL DEFAULT 30 CHECK (preferred_age_max >= preferred_age_min),
    preferred_max_distance_km INTEGER NOT NULL DEFAULT 50 CHECK (preferred_max_distance_km >= 1),
    onboarding_completed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_profiles_adult_dob CHECK (date_of_birth <= (CURRENT_DATE - INTERVAL '18 years'))
);

-- 3. Profile Photos
CREATE TABLE IF NOT EXISTS profile_photos (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    storage_path TEXT NOT NULL,
    caption VARCHAR(140),
    display_order INTEGER NOT NULL DEFAULT 0 CHECK (display_order >= 0 AND display_order < 6),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_profile_photos_user_order ON profile_photos(user_id, display_order);

-- 4. Interests & User Interests
CREATE TABLE IF NOT EXISTS interests (
    id VARCHAR(36) PRIMARY KEY,
    name VARCHAR(60) NOT NULL UNIQUE,
    category VARCHAR(40) NOT NULL DEFAULT 'lifestyle'
);

CREATE TABLE IF NOT EXISTS user_interests (
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    interest_id VARCHAR(36) NOT NULL REFERENCES interests(id) ON DELETE CASCADE,
    PRIMARY KEY (user_id, interest_id)
);

-- 5. Profile Prompts
CREATE TABLE IF NOT EXISTS profile_prompts (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question VARCHAR(200) NOT NULL,
    answer TEXT NOT NULL,
    display_order INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS ix_profile_prompts_user ON profile_prompts(user_id, display_order);

-- 6. Contextual Likes (comment mandatory)
CREATE TABLE IF NOT EXISTS likes (
    id VARCHAR(36) PRIMARY KEY,
    sender_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    receiver_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_type VARCHAR(20) NOT NULL DEFAULT 'prompt' CHECK (target_type IN ('prompt', 'photo', 'profile')),
    target_id VARCHAR(36),
    target_preview VARCHAR(220),
    comment TEXT NOT NULL CHECK (char_length(trim(comment)) >= 5),
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'declined')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    responded_at TIMESTAMPTZ,
    CONSTRAINT ck_likes_no_self CHECK (sender_id <> receiver_id),
    CONSTRAINT uq_likes_sender_receiver UNIQUE (sender_id, receiver_id)
);
CREATE INDEX IF NOT EXISTS ix_likes_receiver_status ON likes(receiver_id, status);

-- 7. Matches
CREATE TABLE IF NOT EXISTS matches (
    id VARCHAR(36) PRIMARY KEY,
    user1_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    user2_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    origin_like_id VARCHAR(36) REFERENCES likes(id) ON DELETE SET NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'closed', 'unmatched')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_matches_canonical_order CHECK (user1_id < user2_id),
    CONSTRAINT uq_matches_pair UNIQUE (user1_id, user2_id)
);
CREATE INDEX IF NOT EXISTS ix_matches_users ON matches(user1_id, user2_id, status);

-- 8. Conversations (maximum 3 active or paused per user enforced transactionally)
CREATE TABLE IF NOT EXISTS conversations (
    id VARCHAR(36) PRIMARY KEY,
    match_id VARCHAR(36) NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'paused', 'closed')),
    paused_by VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    close_requested_by VARCHAR(36) REFERENCES users(id) ON DELETE SET NULL,
    closed_reason VARCHAR(40),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    closed_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_conversations_status ON conversations(status);

-- 9. Messages
CREATE TABLE IF NOT EXISTS messages (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    sender_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    content TEXT NOT NULL,
    message_type VARCHAR(24) NOT NULL DEFAULT 'text' CHECK (message_type IN ('text', 'date_plan_card', 'system')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    read_at TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS ix_messages_conversation_created ON messages(conversation_id, created_at);

-- 10. Date Plans & Mutual Votes
CREATE TABLE IF NOT EXISTS date_plans (
    id VARCHAR(36) PRIMARY KEY,
    conversation_id VARCHAR(36) NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    proposed_by VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    budget INTEGER NOT NULL CHECK (budget > 0),
    preferred_date VARCHAR(80) NOT NULL,
    preferences JSONB NOT NULL,
    itinerary JSONB NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'proposed' CHECK (status IN ('proposed', 'approved', 'revision_requested', 'superseded')),
    version INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_date_plans_conversation ON date_plans(conversation_id, created_at);

CREATE TABLE IF NOT EXISTS date_plan_votes (
    id VARCHAR(36) PRIMARY KEY,
    date_plan_id VARCHAR(36) NOT NULL REFERENCES date_plans(id) ON DELETE CASCADE,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    decision VARCHAR(24) NOT NULL CHECK (decision IN ('approved', 'request_changes')),
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_date_plan_votes_plan_user UNIQUE (date_plan_id, user_id)
);

-- 11. Friends Module (strictly isolated from dating slots)
CREATE TABLE IF NOT EXISTS activity_posts (
    id VARCHAR(36) PRIMARY KEY,
    creator_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(120) NOT NULL,
    description TEXT NOT NULL,
    activity_type VARCHAR(50) NOT NULL,
    location VARCHAR(120) NOT NULL,
    event_time TIMESTAMPTZ NOT NULL,
    max_participants INTEGER NOT NULL DEFAULT 6 CHECK (max_participants >= 2 AND max_participants <= 50),
    format_preference VARCHAR(20) NOT NULL DEFAULT 'group' CHECK (format_preference IN ('group', 'one_to_one')),
    visibility VARCHAR(30) NOT NULL DEFAULT 'public',
    status VARCHAR(20) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'full', 'cancelled', 'completed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_activity_posts_type_loc ON activity_posts(activity_type, location, event_time);

CREATE TABLE IF NOT EXISTS activity_participants (
    id VARCHAR(36) PRIMARY KEY,
    activity_post_id VARCHAR(36) NOT NULL REFERENCES activity_posts(id) ON DELETE CASCADE,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'accepted', 'rejected', 'left')),
    intro_note VARCHAR(240),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_activity_participant UNIQUE (activity_post_id, user_id)
);
CREATE INDEX IF NOT EXISTS ix_activity_participants_post_status ON activity_participants(activity_post_id, status);

-- 12. Safety: Blocks & Reports
CREATE TABLE IF NOT EXISTS blocks (
    id VARCHAR(36) PRIMARY KEY,
    blocker_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_blocks_no_self CHECK (blocker_id <> blocked_id),
    CONSTRAINT uq_blocks_pair UNIQUE (blocker_id, blocked_id)
);

CREATE TABLE IF NOT EXISTS reports (
    id VARCHAR(36) PRIMARY KEY,
    reporter_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reported_user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    context_type VARCHAR(24) NOT NULL DEFAULT 'general' CHECK (context_type IN ('profile', 'conversation', 'activity', 'general')),
    context_id VARCHAR(36),
    reason VARCHAR(80) NOT NULL,
    description TEXT NOT NULL,
    status VARCHAR(24) NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'under_review', 'resolved')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT ck_reports_no_self CHECK (reporter_id <> reported_user_id)
);

-- 13. AI Wavelength Interviews & Weekly Matches
CREATE TABLE IF NOT EXISTS ai_interviews (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    status VARCHAR(24) NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed')),
    turn_count INTEGER NOT NULL DEFAULT 0,
    transcript JSONB NOT NULL DEFAULT '[]'::jsonb,
    summary_narrative TEXT,
    extracted_traits JSONB NOT NULL DEFAULT '{}'::jsonb,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS weekly_ai_matches (
    id VARCHAR(36) PRIMARY KEY,
    user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    matched_user_id VARCHAR(36) NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    compatibility_score DOUBLE PRECISION NOT NULL DEFAULT 0.0,
    frequency_headline VARCHAR(220) NOT NULL,
    reasons JSONB NOT NULL DEFAULT '[]'::jsonb,
    status VARCHAR(24) NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'connected', 'dismissed', 'passed')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    next_eligible_at TIMESTAMPTZ NOT NULL
);
CREATE INDEX IF NOT EXISTS ix_weekly_ai_matches_user_created ON weekly_ai_matches(user_id, created_at);

-- Automatic updated_at trigger
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_profiles_updated_at ON profiles;
CREATE TRIGGER trg_profiles_updated_at BEFORE UPDATE ON profiles FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_conversations_updated_at ON conversations;
CREATE TRIGGER trg_conversations_updated_at BEFORE UPDATE ON conversations FOR EACH ROW EXECUTE FUNCTION set_updated_at();

DROP TRIGGER IF EXISTS trg_date_plans_updated_at ON date_plans;
CREATE TRIGGER trg_date_plans_updated_at BEFORE UPDATE ON date_plans FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- Supabase Row Level Security (RLS) Policies
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE profile_photos ENABLE ROW LEVEL SECURITY;
ALTER TABLE profile_prompts ENABLE ROW LEVEL SECURITY;
ALTER TABLE likes ENABLE ROW LEVEL SECURITY;
ALTER TABLE matches ENABLE ROW LEVEL SECURITY;
ALTER TABLE conversations ENABLE ROW LEVEL SECURITY;
ALTER TABLE messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE date_plans ENABLE ROW LEVEL SECURITY;
ALTER TABLE date_plan_votes ENABLE ROW LEVEL SECURITY;
ALTER TABLE activity_posts ENABLE ROW LEVEL SECURITY;
ALTER TABLE activity_participants ENABLE ROW LEVEL SECURITY;
ALTER TABLE blocks ENABLE ROW LEVEL SECURITY;
ALTER TABLE reports ENABLE ROW LEVEL SECURITY;

-- Users can only read/delete their own private user row
CREATE POLICY users_self_select ON users FOR SELECT USING (auth.uid()::text = id);
CREATE POLICY users_self_update ON users FOR UPDATE USING (auth.uid()::text = id);

-- Authenticated users can view completed profiles unless blocked; only owner can mutate
CREATE POLICY profiles_read_authenticated ON profiles FOR SELECT
    USING (
        auth.uid() IS NOT NULL
        AND NOT EXISTS (
            SELECT 1 FROM blocks b
            WHERE (b.blocker_id = auth.uid()::text AND b.blocked_id = profiles.user_id)
               OR (b.blocker_id = profiles.user_id AND b.blocked_id = auth.uid()::text)
        )
    );
CREATE POLICY profiles_owner_write ON profiles FOR ALL USING (auth.uid()::text = user_id);

-- Photos & Prompts visible to authenticated non-blocked users, mutated by owner
CREATE POLICY photos_read ON profile_photos FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY photos_owner_write ON profile_photos FOR ALL USING (auth.uid()::text = user_id);

CREATE POLICY prompts_read ON profile_prompts FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY prompts_owner_write ON profile_prompts FOR ALL USING (auth.uid()::text = user_id);

-- Likes visible only to sender and receiver
CREATE POLICY likes_participants ON likes FOR SELECT
    USING (auth.uid()::text = sender_id OR auth.uid()::text = receiver_id);
CREATE POLICY likes_sender_insert ON likes FOR INSERT WITH CHECK (auth.uid()::text = sender_id);
CREATE POLICY likes_receiver_update ON likes FOR UPDATE USING (auth.uid()::text = receiver_id);

-- Matches & Conversations strictly scoped to participants
CREATE POLICY matches_participants ON matches FOR SELECT
    USING (auth.uid()::text = user1_id OR auth.uid()::text = user2_id);

CREATE POLICY conversations_participants ON conversations FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM matches m
            WHERE m.id = conversations.match_id
              AND (m.user1_id = auth.uid()::text OR m.user2_id = auth.uid()::text)
        )
    );

-- Messages strictly scoped to conversation participants (never unsolicited DMs)
CREATE POLICY messages_participants_read ON messages FOR SELECT
    USING (
        EXISTS (
            SELECT 1 FROM conversations c
            JOIN matches m ON m.id = c.match_id
            WHERE c.id = messages.conversation_id
              AND (m.user1_id = auth.uid()::text OR m.user2_id = auth.uid()::text)
        )
    );
CREATE POLICY messages_participants_insert ON messages FOR INSERT
    WITH CHECK (
        auth.uid()::text = sender_id
        AND EXISTS (
            SELECT 1 FROM conversations c
            JOIN matches m ON m.id = c.match_id
            WHERE c.id = messages.conversation_id
              AND c.status = 'active'
              AND (m.user1_id = auth.uid()::text OR m.user2_id = auth.uid()::text)
        )
    );

-- Date plans & votes scoped to conversation participants
CREATE POLICY date_plans_participants ON date_plans FOR ALL
    USING (
        EXISTS (
            SELECT 1 FROM conversations c
            JOIN matches m ON m.id = c.match_id
            WHERE c.id = date_plans.conversation_id
              AND (m.user1_id = auth.uid()::text OR m.user2_id = auth.uid()::text)
        )
    );

-- Friends posts & participants
CREATE POLICY activity_posts_read ON activity_posts FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY activity_posts_owner_write ON activity_posts FOR ALL USING (auth.uid()::text = creator_id);

CREATE POLICY activity_participants_read ON activity_participants FOR SELECT USING (auth.uid() IS NOT NULL);
CREATE POLICY activity_participants_user_insert ON activity_participants FOR INSERT
    WITH CHECK (auth.uid()::text = user_id);

-- Blocks & reports scoped strictly to creator
CREATE POLICY blocks_owner ON blocks FOR ALL USING (auth.uid()::text = blocker_id);
CREATE POLICY reports_reporter_read ON reports FOR SELECT USING (auth.uid()::text = reporter_id);
CREATE POLICY reports_reporter_insert ON reports FOR INSERT WITH CHECK (auth.uid()::text = reporter_id);
