import { LucideIcon } from 'lucide-react';
import { Card } from '@/components/ui/card';

interface ExerciseCardProps {
  name: string;
  icon: LucideIcon;
  reps: number;
  accuracy: number;
}

export const ExerciseCard = ({ name, icon: Icon, reps, accuracy }: ExerciseCardProps) => {
  return (
    <Card className="glass p-6 hover:scale-105 transition-all duration-300 cursor-pointer group border-border/50 hover:glow-primary">
      <div className="flex flex-col items-center gap-4">
        <div className="w-16 h-16 rounded-2xl gradient-primary flex items-center justify-center group-hover:animate-pulse-glow">
          <Icon className="w-8 h-8 text-white" />
        </div>
        <h3 className="text-lg font-semibold text-center text-white">{name}</h3>
        <div className="flex gap-4 w-full">
          <div className="flex-1 text-center">
            <p className="text-2xl font-bold text-primary">{reps}</p>
            <p className="text-xs text-muted-foreground">Reps</p>
          </div>
          <div className="flex-1 text-center">
            <p className="text-2xl font-bold text-secondary">{accuracy}%</p>
            <p className="text-xs text-muted-foreground">Accuracy</p>
          </div>
        </div>
      </div>
    </Card>
  );
};
