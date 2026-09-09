import { Suspense } from 'react';
import { Integrations } from '@/features/integrations/integrations';
export default function Page() {
  return (
    <Suspense>
      <Integrations />
    </Suspense>
  );
}
