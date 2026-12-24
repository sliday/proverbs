import type { E2EConfig } from 'e2e';
import { web } from '@e2e-dev/web';

const app = {
  url: process.env.APP_URL ?? 'http://localhost:4180',
  ...(process.env.APP_URL ? {} : { command: { executable: 'node', args: ['src/dev.mjs', '4180'], reuseExisting: true, inheritEnv: ['OPENROUTER_*'] } }),
};

export default {
  targets: [
    { name: 'desktop', engine: web({ viewport: { width: 1440, height: 900 } }), app },
    { name: 'phone', engine: web({ viewport: { width: 390, height: 844 } }), app },
  ],
} satisfies E2EConfig;
