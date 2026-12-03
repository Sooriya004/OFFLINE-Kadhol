import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { LandingPage } from "./pages/LandingPage";
import { RegisterPage } from "./pages/RegisterPage";
import { LoginPage } from "./pages/LoginPage";
import { OnboardingPage } from "./pages/OnboardingPage";
import { DiscoverPage } from "./pages/DiscoverPage";
import { AIMatchPage } from "./pages/AIMatchPage";
import { FullProfilePage } from "./pages/FullProfilePage";
import { IncomingInterestsPage } from "./pages/IncomingInterestsPage";
import { ConnectPage } from "./pages/ConnectPage";
import { FriendsFeedPage } from "./pages/FriendsFeedPage";
import { CreateActivityPage } from "./pages/CreateActivityPage";
import { ActivityDetailPage } from "./pages/ActivityDetailPage";
import { ProfilePage } from "./pages/ProfilePage";
import { EditProfilePage } from "./pages/EditProfilePage";
import { SettingsPage } from "./pages/SettingsPage";
import { SafetyPage } from "./pages/SafetyPage";
import { PrivacyPage, TermsPage } from "./pages/LegalPages";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

function ProtectedRoute({
  children,
  allowIncomplete = false,
}: {
  children: React.ReactNode;
  allowIncomplete?: boolean;
}) {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-canvas flex items-center justify-center">
        <div className="font-serif text-2xl text-muted animate-pulse">OFFLINE</div>
      </div>
    );
  }
  if (!user) {
    return <Navigate to="/login" replace />;
  }
  if (!allowIncomplete && !user.onboarding_completed) {
    return <Navigate to="/onboarding" replace />;
  }
  return <>{children}</>;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/privacy" element={<PrivacyPage />} />
      <Route path="/terms" element={<TermsPage />} />

      <Route
        path="/onboarding"
        element={
          <ProtectedRoute allowIncomplete>
            <OnboardingPage />
          </ProtectedRoute>
        }
      />

      <Route
        path="/discover"
        element={
          <ProtectedRoute>
            <DiscoverPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/ai-match"
        element={
          <ProtectedRoute>
            <AIMatchPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/users/:userId"
        element={
          <ProtectedRoute>
            <FullProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/interests"
        element={
          <ProtectedRoute>
            <IncomingInterestsPage />
          </ProtectedRoute>
        }
      />

      {/* Unified Chat + Embedded AI Date Planner */}
      <Route
        path="/connect"
        element={
          <ProtectedRoute>
            <ConnectPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/matches"
        element={
          <ProtectedRoute>
            <ConnectPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/connect/:conversationId"
        element={
          <ProtectedRoute>
            <ConnectPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/connect/:conversationId/plan"
        element={
          <ProtectedRoute>
            <ConnectPage initialPlannerOpen />
          </ProtectedRoute>
        }
      />
      <Route path="/plan" element={<Navigate to="/connect" replace />} />

      <Route
        path="/friends"
        element={
          <ProtectedRoute>
            <FriendsFeedPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/friends/new"
        element={
          <ProtectedRoute>
            <CreateActivityPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/friends/:postId"
        element={
          <ProtectedRoute>
            <ActivityDetailPage />
          </ProtectedRoute>
        }
      />

      <Route
        path="/profile"
        element={
          <ProtectedRoute>
            <ProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/profile/edit"
        element={
          <ProtectedRoute>
            <EditProfilePage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedRoute allowIncomplete>
            <SettingsPage />
          </ProtectedRoute>
        }
      />
      <Route
        path="/safety"
        element={
          <ProtectedRoute allowIncomplete>
            <SafetyPage />
          </ProtectedRoute>
        }
      />

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <BrowserRouter>
          <AppRoutes />
        </BrowserRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

export default App;
