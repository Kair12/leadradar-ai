import { Suspense } from 'react';
import { Automations } from '@/features/automations/automations';
export default function Page() {
  return (
    <Suspense>
      <Automations />
    </Suspense>
  );
}
