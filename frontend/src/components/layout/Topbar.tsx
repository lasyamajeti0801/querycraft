import { LogOut, Moon, Sun, User } from "lucide-react";
import { Link } from "react-router-dom";
import { useTheme } from "@/contexts/ThemeContext";
import { useAuth } from "@/contexts/AuthContext";
import { GlobalSearch } from "./GlobalSearch";
import { WorkspaceSwitcher } from "@/components/workspace/WorkspaceSwitcher";
import { Button } from "@/components/ui/button";

export function Topbar() {
  const { theme, toggleTheme } = useTheme();
  const { user, logout } = useAuth();

  return (
    <header className="flex h-14 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 dark:border-slate-800 dark:bg-slate-900">
      <GlobalSearch />
      <div className="flex items-center gap-2">
        <WorkspaceSwitcher />
        <Button variant="ghost" size="sm" aria-label="Toggle color theme" onClick={toggleTheme}>
          {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          <span className="hidden sm:inline">{theme === "dark" ? "Light" : "Dark"}</span>
        </Button>
        {user ? (
          <div className="flex items-center gap-2">
            <Link to="/account" className="flex items-center gap-1.5 text-xs font-medium text-slate-700 dark:text-slate-200">
              <User className="h-4 w-4" />
              <span className="hidden md:inline">{user.full_name}</span>
            </Link>
            <Button variant="outline" size="sm" onClick={logout} aria-label="Sign out">
              <LogOut className="h-3.5 w-3.5" />
            </Button>
          </div>
        ) : (
          <Link to="/login">
            <Button size="sm">Sign In</Button>
          </Link>
        )}
      </div>
    </header>
  );
}
