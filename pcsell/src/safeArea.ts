import { SafeArea } from "@apps-in-toss/web-framework";

// 하단 버튼이 홈 인디케이터에 겹치지 않도록 기기별 실제 여백을 CSS 변수로 넘긴다.
export function initSafeArea(): () => void {
  const apply = (insets: { bottom: number }) => {
    document.documentElement.style.setProperty("--inset-bottom", `${insets.bottom}px`);
  };
  try {
    apply(SafeArea.get());
  } catch {
    apply({ bottom: 0 });
  }
  try {
    return SafeArea.subscribe({ onEvent: apply });
  } catch {
    return () => {};
  }
}
