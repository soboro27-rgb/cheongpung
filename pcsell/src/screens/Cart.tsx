import { useEffect, useState } from "react";
import { api } from "../api";
import { Page } from "../components/ui";
import { itemSpec, itemTitle, won, type Estimate, type Item } from "../model";
import { go } from "../router";
import { setDraft, startItem, useDraft } from "../store";

export default function Cart() {
  const { items } = useDraft();
  const [data, setData] = useState<{ items: Item[]; results: Estimate[] } | null>(null);
  const [error, setError] = useState("");
  const [turn, setTurn] = useState(0);
  const [removing, setRemoving] = useState("");

  useEffect(() => {
    if (!items.length) return;
    let alive = true;
    api.estimate(items)
      .then((results) => alive && (setData({ items, results }), setError("")))
      .catch((e: Error) => alive && setError(e.message));
    return () => { alive = false; };
  }, [items, turn]);

  if (!items.length) {
    return (
      <Page footer={<button type="button" className="btn" onClick={startItem}>기기 추가하기</button>}>
        <h1>담은 기기가<br />없어요</h1>
      </Page>
    );
  }

  const results = data?.items === items ? data.results : null;
  const priced = results ? items.map((item, n) => ({ item, price: results[n]?.price ?? null })) : [];
  const total = priced.reduce((s, p) => s + (p.price ?? 0) * p.item.quantity, 0);
  const pending = priced.filter((p) => p.price === null).length;

  const edit = (item: Item) => {
    setDraft((d) => ({ ...d, current: item }));
    go(`/q/${item.id}/0`);
  };
  const remove = (id: string) => {
    if (removing !== id) return setRemoving(id);
    setDraft((d) => ({ ...d, items: d.items.filter((i) => i.id !== id), current: null }));
    setRemoving("");
  };

  return (
    <Page footer={
      <>
        <button type="button" className="btn" onClick={() => go("/contact")}>신청 계속하기</button>
        <button type="button" className="btn ghost" onClick={startItem}>+ 다른 기기 추가</button>
      </>
    }>
      <h1>총 {items.reduce((s, i) => s + i.quantity, 0)}대를<br />담았어요</h1>
      {items.map((item, n) => {
        const r = results?.[n];
        return (
          <div key={item.id} className="card">
            <div className="row">
              <strong>{itemTitle(item)}</strong>
              <span className="tag">{item.quantity}대</span>
            </div>
            <span className="meta">{itemSpec(item)}</span>
            {r && r.price !== null ? (
              <p className="price">{won(r.price * item.quantity)}</p>
            ) : (
              <p className="price none">{r ? r.guide || "검수 후 산정" : error ? "-" : "가견적 계산 중이에요…"}</p>
            )}
            <div className="row end">
              <button type="button" className="mini" onClick={() => edit(item)}>수정</button>
              <button type="button" className={`mini${removing === item.id ? " danger" : ""}`} onClick={() => remove(item.id)}>
                {removing === item.id ? "한 번 더 눌러 삭제" : "삭제"}
              </button>
            </div>
          </div>
        );
      })}
      {error ? (
        <>
          <p className="error">{error}</p>
          <button type="button" className="link" onClick={() => { setError(""); setTurn((t) => t + 1); }}>가견적 다시 불러오기</button>
        </>
      ) : (
        <div className="total">
          <span>가견적 합계</span>
          <strong>{!results ? "계산 중…" : pending === items.length ? "검수 후 산정" : won(total)}</strong>
          {pending > 0 && pending < items.length && <span>미산정 {pending}건 제외</span>}
        </div>
      )}
      <p className="hint">가견적은 입력하신 정보 기준이에요. 작동 불량이나 심한 외관 파손이 있으면 검수 후 견적 금액이 달라질 수 있어요.</p>
    </Page>
  );
}
