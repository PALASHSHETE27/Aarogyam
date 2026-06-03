import { Trophy, Target, Flame, Award } from 'lucide-react';
import { Navbar } from '@/components/Navbar';
import { Card } from '@/components/ui/card';
import { useAuth } from '@/contexts/AuthContext';
import { Badge } from '@/components/ui/badge';

const achievements = [
  { icon: Trophy, title: 'Posture Pro', description: 'Maintained 90%+ posture score for 7 days', earned: true },
  { icon: Flame, title: '10-Day Streak', description: 'Completed workouts for 10 consecutive days', earned: true },
  { icon: Target, title: 'AI Guru', description: 'Completed 50 AI-analyzed sessions', earned: false },
  { icon: Award, title: 'Century Club', description: 'Reached 100 total reps in one session', earned: true },
];

const sessionHistory = [
  { date: '2024-01-10', exercise: 'Push-Ups', reps: 45, score: 92 },
  { date: '2024-01-09', exercise: 'Squats', reps: 60, score: 88 },
  { date: '2024-01-08', exercise: 'Lunges', reps: 40, score: 85 },
  { date: '2024-01-07', exercise: 'Sit-Ups', reps: 50, score: 90 },
  { date: '2024-01-06', exercise: 'Planks', reps: 30, score: 87 },
];

export default function Profile() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen pb-20 bg-gradient-to-br from-gray-950 via-gray-900 to-black text-white">
      <Navbar />
      
      <div className="container mx-auto px-4 pt-24 max-w-6xl">
        <div className="mb-8 animate-fade-in">
          <h1 className="text-4xl font-bold mb-2 text-white">Your Profile</h1>
          <p className="text-gray-400 text-lg">Track your fitness journey</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="glass p-6 border-border/50 animate-slide-up text-gray-100">
            <div className="text-center mb-6">
              <div className="w-24 h-24 rounded-full gradient-primary mx-auto flex items-center justify-center text-4xl font-bold text-white mb-4 glow-primary">
                {user?.name.charAt(0).toUpperCase()}
              </div>
              <h2 className="text-2xl font-bold mb-1 text-white">{user?.name}</h2>
              <p className="text-gray-400">{user?.email}</p>
            </div>

            <div className="space-y-4">
              <div className="glass p-4 rounded-lg border border-border/50">
                <p className="text-sm text-gray-400 mb-1">Age</p>
                <p className="text-lg font-semibold text-white">{user?.age} years</p>
              </div>
              <div className="glass p-4 rounded-lg border border-border/50">
                <p className="text-sm text-gray-400 mb-1">Goal</p>
                <p className="text-lg font-semibold text-white">{user?.goal}</p>
              </div>
            </div>
          </Card>

          <div className="lg:col-span-2 space-y-6">
            <Card className="glass p-6 border-border/50 animate-slide-up text-gray-100" style={{ animationDelay: '0.1s' }}>
              <h3 className="text-2xl font-bold mb-6 text-white">Achievements</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {achievements.map((achievement) => (
                  <div
                    key={achievement.title}
                    className={`glass p-4 rounded-lg border ${
                      achievement.earned ? 'border-primary/50 glow-primary' : 'border-border/50 opacity-60'
                    }`}
                  >
                    <div className="flex items-start gap-4">
                      <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${
                        achievement.earned ? 'gradient-primary' : 'bg-muted'
                      }`}>
                        <achievement.icon className="w-6 h-6 text-white" />
                      </div>
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <h4 className="font-semibold text-white">{achievement.title}</h4>
                          {achievement.earned && (
                            <Badge className="bg-primary/20 text-primary border-primary/50">
                              Earned
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-gray-400">{achievement.description}</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="glass p-6 border-border/50 animate-slide-up text-gray-100" style={{ animationDelay: '0.2s' }}>
              <h3 className="text-2xl font-bold mb-6 text-white">Session History</h3>
              <div className="space-y-3">
                {sessionHistory.map((session) => (
                  <div
                    key={session.date}
                    className="glass p-4 rounded-lg border border-border/50 flex items-center justify-between hover:border-primary/50 transition-colors"
                  >
                    <div>
                      <p className="font-semibold mb-1 text-white">{session.exercise}</p>
                      <p className="text-sm text-gray-400">{session.date}</p>
                    </div>
                    <div className="flex gap-6 text-right">
                      <div>
                        <p className="text-2xl font-bold text-primary">{session.reps}</p>
                        <p className="text-xs text-gray-400">Reps</p>
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-secondary">{session.score}%</p>
                        <p className="text-xs text-gray-400">Score</p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </Card>
          </div>
        </div>
      </div>
    </div>
  );
}