import { Suspense } from 'react';
import { Sources } from '@/features/sources/sources';
export default function Page() {
  return (
    <Suspense>
      <Sources />
    </Suspense>
  );
}
