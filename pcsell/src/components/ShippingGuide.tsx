import { useEffect, useState } from "react";
import { api } from "../api";
import type { Application, Shipping } from "../model";

/** 접수한 뒤 택배를 어떻게 보내면 되는지 */
export default function ShippingGuide({ app }: { app: Application }) {
  const [to, setTo] = useState<Shipping | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let alive = true;
    api.shipping()
      .then((r) => alive && setTo(r))
      .catch((e: Error) => alive && setError(e.message));
    return () => { alive = false; };
  }, []);

  const pickup = app.delivery === "pickup";
  return (
    <div className="card">
      <strong>{pickup ? "택배를 접수해 드릴게요" : "이곳으로 택배를 보내주세요"}</strong>
      {pickup && <span className="meta address">{app.courier || "접수한 택배 정보는 여기에서 알려드려요."}</span>}
      {!pickup && error && <span className="meta">{error}</span>}
      {!pickup && to && (to.address ? (
        <span className="meta address">
          {to.name} {to.phone}<br />{to.address}
        </span>
      ) : (
        <span className="meta">보내실 주소는 담당자가 안내해 드려요.</span>
      ))}
      {to?.note && <span className="meta">{to.note}</span>}
      <span className="meta">상자에 신청번호 <b>#{app.id}</b> 를 적고, 흔들리지 않게 완충재로 포장해 주세요.</span>
    </div>
  );
}
