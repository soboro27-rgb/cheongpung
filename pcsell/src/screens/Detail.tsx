import { useState } from "react";
import { api } from "../api";
import ShippingGuide from "../components/ShippingGuide";
import { Page } from "../components/ui";
import { amountText, won, type Application } from "../model";
import { useApplications } from "../useApplications";

const NEXT: Record<string, string> = {
  collected: "택배를 받아 검수하고 있어요.",
  priced: "검수가 끝났어요. 금액을 확인하고 승인해 주세요. 궁금한 점은 담당자에게 문의해 주세요.",
  branch_confirmed: "승인해 주셨어요. 확인 후 입금해 드려요.",
  completed: "입금이 끝났어요.",
};

export default function Detail({ id }: { id: number }) {
  const { list, error, reload } = useApplications();
  const [updated, setUpdated] = useState<Application | null>(null);
  const [sending, setSending] = useState(false);
  const [failed, setFailed] = useState("");
  const app = updated ?? list?.find((a) => a.id === id);

  if (!app) {
    return (
      <Page footer={error ? <button type="button" className="btn" onClick={reload}>다시 불러오기</button> : undefined}>
        <p className={error ? "error" : "hint"}>{error || (list ? "신청 내역을 찾을 수 없어요." : "불러오는 중이에요…")}</p>
      </Page>
    );
  }

  const approve = async (amount: number) => {
    setSending(true);
    setFailed("");
    try {
      setUpdated(await api.confirmPrice(app.id, amount));
    } catch (e) {
      setFailed((e as Error).message);
      setUpdated(null);
      reload();
    }
    setSending(false);
  };

  const amount = app.status === "priced" ? app.payout : null;
  const button = amount === null ? null : (
    <button type="button" className="btn" disabled={sending} onClick={() => approve(amount)}>{won(amount)} 승인하기</button>
  );

  return (
    <Page footer={button || failed ? <>{failed && <p className="error">{failed}</p>}{button}</> : undefined}>
      <p className="tag inline">{app.status_label}</p>
      <h1>{app.title}</h1>
      <p className="hint">{app.date} 접수 · {app.count}대 · {amountText(app)}</p>
      {NEXT[app.status] && <p className="hint">{NEXT[app.status]}</p>}

      {app.status === "submitted" && <ShippingGuide app={app} />}
      {app.payout !== null && (
        <div className="total">
          <span>{app.status === "completed" ? "입금한 금액" : "검수 후 최종 금액"}</span>
          <strong>{won(app.payout)}</strong>
          <span>입금 계좌 {app.account}</span>
        </div>
      )}
      {app.note && (
        <div className="card">
          <strong>검수 의견</strong>
          <span className="meta">{app.note}</span>
        </div>
      )}

      <h2>신청한 기기</h2>
      {app.items.map((item, n) => (
        <div key={n} className="card">
          <div className="row"><strong>{item.name}</strong><span className="tag">{item.quantity}대</span></div>
          {item.amount !== null && <p className="price">{won(item.amount)}</p>}
        </div>
      ))}
    </Page>
  );
}
