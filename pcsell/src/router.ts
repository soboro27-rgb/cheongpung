import { useEffect, useState } from "react";

// 화면 전환은 해시 라우팅 — 스와이프·시스템 뒤로가기가 그대로 이전 화면으로 동작한다.
const read = () => window.location.hash.replace(/^#/, "") || "/";

export function useHashRoute() {
  const [route, setRoute] = useState(read);
  useEffect(() => {
    const on = () => {
      setRoute(read());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", on);
    return () => window.removeEventListener("hashchange", on);
  }, []);
  return route;
}

export function go(path: string) {
  window.location.hash = path;
}

/** 지금 화면을 바꿔치기 (뒤로가기로 돌아오지 않는다) */
export function replace(path: string) {
  window.location.replace(`#${path}`);
}
