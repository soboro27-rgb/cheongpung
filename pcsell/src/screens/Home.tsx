import { useState } from "react";
import { Page } from "../components/ui";
import { amountText } from "../model";
import { go } from "../router";
import { clearDraft, startItem, useDraft } from "../store";
import { useApplications } from "../useApplications";

export default function Home() {
  const draft = useDraft();
  const unfinished = draft.current?.category && !draft.items.some((i) => i.id === draft.current?.id);
  const hasDraft = draft.items.length > 0 || !!unfinished;
  const [confirming, setConfirming] = useState(false);
  const { list, error, reload } = useApplications();

  const resume = () => {
    // 담은 기기가 있으면 목록을 거쳐, 묻는 중이던 기기가 있으면 그 질문으로
    if (draft.items.length) go("/cart");
    if (unfinished) go(`/q/${draft.current?.id}/0`);
  };
  const restart = () => {
    if (!confirming) return setConfirming(true);
    clearDraft();
    startItem();
  };

  return (
    <Page>
      <h1 className="hero">집에 잠자는<br />IT 장비를<br />판매해보세요</h1>
      <p className="hint">질문에 답하고 가견적을 확인하세요. 택배로 보내면 검수 후 입금해 드려요.</p>
      <div className="actions">
        {hasDraft ? (
          <>
            <button type="button" className="btn" onClick={resume}>작성하던 신청 이어하기</button>
            <button type="button" className="btn ghost" onClick={restart}>
              {confirming ? "작성하던 내용 지우고 시작" : "새로 신청하기"}
            </button>
          </>
        ) : (
          <button type="button" className="btn" onClick={startItem}>PC 매각 신청하기</button>
        )}
      </div>

      <h2>내 신청</h2>
      {error && (
        <>
          <p className="error">{error}</p>
          <button type="button" className="link" onClick={reload}>다시 불러오기</button>
        </>
      )}
      {!error && !list && <p className="hint">불러오는 중이에요…</p>}
      {list?.length === 0 && <p className="hint">아직 신청한 내역이 없어요.</p>}
      {list?.map((a) => (
        <button type="button" key={a.id} className="card tap" onClick={() => go(`/app/${a.id}`)}>
          <span className="row">
            <strong>{a.title}</strong>
            <span className="tag">{a.status_label}</span>
          </span>
          <span className="meta">{a.date} · {a.count}대 · {amountText(a)}</span>
        </button>
      ))}
    </Page>
  );
}
