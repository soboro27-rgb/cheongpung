import { useEffect, useRef, useState } from "react";
import { graniteEvent, Screen } from "@apps-in-toss/web-framework";
import "./App.css";
import type { Application } from "./model";
import { replace, useHashRoute } from "./router";
import { initSafeArea } from "./safeArea";
import Cart from "./screens/Cart";
import Contact from "./screens/Contact";
import Detail from "./screens/Detail";
import Done from "./screens/Done";
import Home from "./screens/Home";
import Question from "./screens/Question";

function App() {
  const route = useHashRoute();
  const routeRef = useRef(route);
  useEffect(() => {
    routeRef.current = route;
  }, [route]);
  const [sent, setSent] = useState<Application | null>(null);

  useEffect(() => initSafeArea(), []);

  // 상단 내비게이션의 뒤로가기(시스템 뒤로가기 포함). 첫 화면이면 미니앱 종료,
  // 접수 완료 화면에서는 처음으로, 그 밖에는 한 단계 이전 화면으로.
  useEffect(() => {
    return graniteEvent.addEventListener("backEvent", {
      onEvent: () => {
        if (routeRef.current === "/") void Screen.close();
        else if (routeRef.current.startsWith("/done/")) replace("/");
        else window.history.back();
      },
    });
  }, []);

  const [, page, id, n] = route.split("/");
  if (page === "q") return <Question key={`${id}/${n}`} id={id} n={Number(n) || 0} />;
  if (page === "cart") return <Cart />;
  if (page === "contact") return <Contact onSent={setSent} />;
  if (page === "done") return <Done app={sent?.id === Number(id) ? sent : null} />;
  if (page === "app") return <Detail key={id} id={Number(id)} />;
  return <Home />;
}

export default App;
