import { Activity, Target, Zap, Trophy, Flame, Heart } from 'lucide-react';
import { Navbar } from '@/components/Navbar';
import { StatsWidget } from '@/components/StatsWidget';
import { ExerciseCard } from '@/components/ExerciseCard';
import { useAuth } from '@/contexts/AuthContext';
import { Card } from '@/components/ui/card';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts';

const exercises = [
  { name: 'Push-Ups', icon: Activity, reps: 45, accuracy: 92 },
  { name: 'Squats', icon: Flame, reps: 60, accuracy: 88 },
  { name: 'Lunges', icon: Target, reps: 40, accuracy: 85 },
  { name: 'Jumping Jacks', icon: Zap, reps: 100, accuracy: 95 },
  { name: 'Sit-Ups', icon: Activity, reps: 50, accuracy: 90 },
  { name: 'Planks', icon: Target, reps: 30, accuracy: 87 },
  { name: 'Bicep Curls', icon: Flame, reps: 35, accuracy: 91 },
  { name: 'Tricep Dips', icon: Activity, reps: 25, accuracy: 89 },
  { name: 'Crunches', icon: Heart, reps: 55, accuracy: 93 },
  { name: 'Shoulder Press', icon: Trophy, reps: 30, accuracy: 86 },
];

const chartData = [
  { day: 'Mon', reps: 80 },
  { day: 'Tue', reps: 95 },
  { day: 'Wed', reps: 110 },
  { day: 'Thu', reps: 105 },
  { day: 'Fri', reps: 130 },
  { day: 'Sat', reps: 145 },
  { day: 'Sun', reps: 120 },
];

// Custom tooltip: shows day and reps clearly
function CustomTooltip({ active, payload, label }: any) {
  if (!active || !payload || !payload.length) return null;
  const entry = payload[0];
  const value = entry?.value ?? '';
  return (
    <div style={{
      backgroundColor: 'hsl(var(--card))',
      border: `1px solid hsl(var(--border))`,
      borderRadius: 10,
      padding: '8px 12px',
      color: 'white',
      boxShadow: '0 6px 20px rgba(0,0,0,0.35)',
      minWidth: 96,
    }}>
      <div style={{ color: 'hsl(var(--muted-foreground))', fontSize: 12, marginBottom: 6 }}>{label}</div>
      <div style={{ fontSize: 16, fontWeight: 700, color: 'hsl(var(--primary))' }}>
        {value} reps
      </div>
    </div>
  );
}

export default function Dashboard() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen pb-20 bg-gradient-to-br from-gray-950 via-gray-900 to-black text-white">
      <Navbar />
      
      <div className="container mx-auto px-4 pt-24 max-w-6xl">
        <div className="mb-8 animate-fade-in">
          <h1 className="text-4xl font-bold mb-2 text-white">
            Welcome back, <span className="bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">{user?.name}!</span>
          </h1>
          <p className="text-gray-400 text-lg">Consistency beats intensity. Keep pushing! 💪</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8 animate-slide-up">
          <StatsWidget title="Weekly Reps" value="132" icon={Flame} gradient="primary" />
          <StatsWidget title="Avg Posture Score" value="83%" icon={Target} gradient="accent" />
          <StatsWidget title="AI Sessions" value="6" icon={Trophy} gradient="secondary" />
        </div>

        <Card className="glass p-6 mb-8 border-border/50 animate-slide-up text-gray-100" style={{ animationDelay: '0.1s' }}>
          <h2 className="text-2xl font-bold mb-4 text-white">Improvement Over Time</h2>
          <ResponsiveContainer width="100%" height={300}>
            <LineChart data={chartData}>
              <CartesianGrid strokeDasharray="3 3" stroke="hsl(var(--border))" />
              <XAxis dataKey="day" stroke="hsl(var(--muted-foreground))" />
              <YAxis stroke="hsl(var(--muted-foreground))" />
              
              <Tooltip
                content={<CustomTooltip />}
                cursor={{ stroke: 'hsl(var(--border))', strokeDasharray: '3 3' }}
                wrapperStyle={{ outline: 'none' }}
              />

              <Line
                type="monotone"
                dataKey="reps"
                stroke="hsl(var(--primary))"
                strokeWidth={3}
                dot={{ fill: 'hsl(var(--primary))', r: 6 }}
                activeDot={{ r: 9, stroke: 'white', strokeWidth: 2, fill: 'hsl(var(--primary))' }}
              />
            </LineChart>
          </ResponsiveContainer>
        </Card>

        <div className="mb-6">
          <h2 className="text-2xl font-bold mb-2 text-white">Your Exercises</h2>
          <p className="text-gray-400">Track your progress across different workouts</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-4 animate-slide-up text-gray-100" style={{ animationDelay: '0.2s' }}>
          {exercises.map((exercise, index) => (
            <div key={exercise.name} style={{ animationDelay: `${0.3 + index * 0.05}s` }} className="animate-fade-in">
              <ExerciseCard {...exercise} />
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
