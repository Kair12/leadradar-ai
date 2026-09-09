import { Suspense } from 'react';
import { Wizard } from '@/features/projects/wizard';
export default function Page() {
  return (
    <Suspense>
      <Wizard />
    </Suspense>
  );
}
