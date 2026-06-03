import { Link, useLocation } from 'react-router-dom';
import { Dumbbell, Upload, Video, User, LogOut } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { useAuth } from '@/contexts/AuthContext';

export const Navbar = () => {
  const location = useLocation();
  const { user, logout } = useAuth();

  const isActive = (path: string) => location.pathname === path;

  if (!user) return null;

  return (
    <nav className="fixed top-0 left-0 right-0 z-50 glass border-b border-border/50">
      <div className="container mx-auto px-4 py-4">
        <div className="flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2 group">
            <div className="w-10 h-10 rounded-xl gradient-primary flex items-center justify-center glow-primary group-hover:scale-110 transition-transform">
              <Dumbbell className="w-6 h-6 text-white" />
            </div>
            <span className="text-2xl font-bold bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">
              Aarogyam
            </span>
          </Link>

          <div className="flex items-center gap-2">
            <Link to="/">
              <Button
                variant={isActive('/') ? 'default' : 'ghost'}
                className={isActive('/') ? 'gradient-primary' : ''}
              >
                <Dumbbell className="w-4 h-4 mr-2" />
                Dashboard
              </Button>
            </Link>
            <Link to="/upload">
              <Button
                variant={isActive('/upload') ? 'default' : 'ghost'}
                className={isActive('/upload') ? 'gradient-primary' : ''}
              >
                <Upload className="w-4 h-4 mr-2" />
                Upload
              </Button>
            </Link>
            <Link to="/live">
              <Button
                variant={isActive('/live') ? 'default' : 'ghost'}
                className={isActive('/live') ? 'gradient-primary' : ''}
              >
                <Video className="w-4 h-4 mr-2" />
                Live Feed
              </Button>
            </Link>
            <Link to="/profile">
              <Button
                variant={isActive('/profile') ? 'default' : 'ghost'}
                className={isActive('/profile') ? 'gradient-primary' : ''}
              >
                <User className="w-4 h-4 mr-2" />
                Profile
              </Button>
            </Link>
            <Button variant="ghost" onClick={logout} className="text-destructive">
              <LogOut className="w-4 h-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </div>
    </nav>
  );
};
