import { LucideIcon } from 'lucide-react';
import { Card } from '@/components/ui/card';

interface StatsWidgetProps {
  title: string;
  value: string | number;
  icon: LucideIcon;
  gradient?: 'primary' | 'accent' | 'secondary';
}

export const StatsWidget = ({ title, value, icon: Icon, gradient = 'primary' }: StatsWidgetProps) => {
  const gradientClass = `gradient-${gradient}`;
  
  return (
    <Card className="glass p-6 border-border/50 hover:scale-105 transition-all duration-300">
      <div className="flex items-center justify-between">
        <div>
          <p className="text-sm text-muted-foreground mb-1">{title}</p>
          <p className="text-3xl font-bold text-white">{value}</p>

        </div>
        <div className={`w-14 h-14 rounded-xl ${gradientClass} flex items-center justify-center glow-primary`}>
          <Icon className="w-7 h-7 text-white" />
        </div>
      </div>
    </Card>
  );
};
