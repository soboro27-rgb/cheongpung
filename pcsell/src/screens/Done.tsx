import ShippingGuide from "../components/ShippingGuide";
import { Page } from "../components/ui";
import { won, type Application } from "../model";
import { go, replace } from "../router";

export default function Done({ app }: { app: Application | null }) {
  return (
    <Page footer={
      <>
        <button type="button" className="btn" onClick={() => replace("/")}>처음으로</button>
        {app && <button type="button" className="btn ghost" onClick={() => go(`/app/${app.id}`)}>신청 내역 보기</button>}
      </>
    }>
      <div className="check" aria-hidden="true">
        <svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round">
          <path d="M5 12.5l4.5 4.5L19 7.5" />
        </svg>
      </div>
      <h1 className="center">신청이<br />접수됐어요</h1>
      {app && (
        <>
          <p className="hint center">{app.count}대 · 검수 후 최종 금액을 알려드려요.</p>
          <div className="total center">
            <span>가견적 합계</span>
            <strong>{app.estimate ? won(app.estimate) : "검수 후 산정"}</strong>
            {app.estimate > 0 && app.pending > 0 && <span>미산정 {app.pending}건 제외</span>}
          </div>
          <ShippingGuide app={app} />
        </>
      )}
    </Page>
  );
}
