import { defineConfig } from '@apps-in-toss/web-framework/config';

export default defineConfig({
  appName: 'pcsell',
  permissions: [],
  // 상단 내비게이션(뒤로가기·앱 이름)은 토스가 그린다
  navigationBar: {
    withBackButton: true,
  },
  webBundleDir: 'dist',
});
