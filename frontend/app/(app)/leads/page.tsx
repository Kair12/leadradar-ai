import { Suspense } from 'react';
import { Leads } from '@/features/leads/leads';
export default function Page() {
  return (
    <Suspense>
      <Leads />
    </Suspense>
  );
}
