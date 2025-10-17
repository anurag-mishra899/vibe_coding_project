import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";

import { ArrowLeft, LogOut, Settings2, UserCircle2 } from "lucide-react";

import { Button } from "../../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../../components/ui/card";
import { Input } from "../../components/ui/input";
import { useAuth } from "../auth/AuthContext";

export function ProfilePage() {
  const navigate = useNavigate();
  const { user, updateUserProfile, refreshProfile, logout } = useAuth();
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [email, setEmail] = useState(user?.email ?? "");
  const [avatarUrl, setAvatarUrl] = useState(user?.avatar_url ?? "");
  const [pending, setPending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    setFullName(user?.full_name ?? "");
    setEmail(user?.email ?? "");
    setAvatarUrl(user?.avatar_url ?? "");
  }, [user]);

  const handleMenuAction = useCallback(
    async (action: "profile" | "logout") => {
      setMenuOpen(false);
      if (action === "profile") {
        navigate("/profile");
        return;
      }
      await logout();
      navigate("/login", { replace: true });
    },
    [logout, navigate],
  );

  useEffect(() => {
    if (!menuOpen) {
      return;
    }
    const handleClick = (event: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(event.target as Node)) {
        setMenuOpen(false);
      }
    };
    const handleKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMenuOpen(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    document.addEventListener("keydown", handleKey);
    return () => {
      document.removeEventListener("mousedown", handleClick);
      document.removeEventListener("keydown", handleKey);
    };
  }, [menuOpen]);

  const handleSubmit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPending(true);
    setMessage(null);
    try {
      await updateUserProfile({
        full_name: fullName || undefined,
        email: email || undefined,
        avatar_url: avatarUrl || undefined,
      });
      setMessage("Profile updated successfully.");
      await refreshProfile();
    } catch (error) {
      console.error(error);
      setMessage("Unable to update profile. Please try again.");
    } finally {
      setPending(false);
    }
  };

  if (!user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-muted/30">
        <div className="text-sm text-muted-foreground">Loading profile...</div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col bg-[hsl(var(--background))]">
      <header className="bg-yellow-400 px-6 py-4 shadow">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              type="button"
              variant="ghost"
              className="flex items-center gap-2 text-gray-900 hover:bg-yellow-300"
              onClick={() => navigate("/")}
            >
              <ArrowLeft className="h-4 w-4" />
              Back to Chat
            </Button>
            <h1 className="text-2xl font-semibold text-gray-900">Personal Finance Chatbot</h1>
          </div>
          <div className="relative" ref={menuRef}>
            <Button
              type="button"
              variant="ghost"
              className="flex items-center gap-2 text-gray-900 hover:bg-yellow-300"
              onClick={() => setMenuOpen((prev) => !prev)}
            >
              {user?.avatar_url ? (
                <img
                  src={user.avatar_url}
                  alt={user.full_name ?? user.username}
                  className="h-8 w-8 rounded-full object-cover"
                />
              ) : (
                <UserCircle2 className="h-5 w-5" />
              )}
              <span className="text-sm font-medium">
                {user?.full_name ?? user?.username ?? "Profile"}
              </span>
            </Button>
            {menuOpen && (
              <div className="absolute right-0 z-50 mt-2 w-48 rounded-md border border-border bg-background py-2 shadow-lg">
                <p className="px-4 pb-2 text-xs font-semibold uppercase text-muted-foreground">
                  Account
                </p>
                <button
                  type="button"
                  className="flex w-full items-center gap-2 px-4 py-2 text-left text-sm hover:bg-muted"
                  onClick={() => handleMenuAction("profile")}
                >
                  <Settings2 className="h-4 w-4" />
                  View Profile
                </button>
                <div className="my-2 border-t border-border" />
                <button
                  type="button"
                  className="flex w-full items-center gap-2 px-4 py-2 text-left text-sm text-red-600 hover:bg-red-50 hover:text-red-700"
                  onClick={() => handleMenuAction("logout")}
                >
                  <LogOut className="h-4 w-4" />
                  Logout
                </button>
              </div>
            )}
          </div>
        </div>
      </header>

      <main className="flex flex-1 items-center justify-center bg-muted/30 px-4 py-10">
        <Card className="w-full max-w-2xl">
          <CardHeader>
            <CardTitle className="text-2xl font-semibold">Your Profile</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSubmit} className="space-y-6">
              <div className="grid gap-4 md:grid-cols-2">
                <div className="space-y-2">
                  <label className="text-sm font-medium">Full Name</label>
                  <Input value={fullName} onChange={(event) => setFullName(event.target.value)} />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">Email</label>
                  <Input
                    type="email"
                    value={email}
                    onChange={(event) => setEmail(event.target.value)}
                    placeholder="you@example.com"
                  />
                </div>
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Avatar URL</label>
                <Input
                  value={avatarUrl}
                  onChange={(event) => setAvatarUrl(event.target.value)}
                  placeholder="https://..."
                />
              </div>
              {avatarUrl && (
                <div className="flex items-center gap-4">
                  <img
                    src={avatarUrl}
                    alt="Avatar preview"
                    className="h-16 w-16 rounded-full object-cover"
                    onError={() => setMessage("Avatar preview failed to load.")}
                  />
                  <span className="text-sm text-muted-foreground">Preview</span>
                </div>
              )}
              {message && <p className="text-sm text-muted-foreground">{message}</p>}
              <div className="flex justify-end">
                <Button type="submit" disabled={pending}>
                  {pending ? "Saving..." : "Save Changes"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
