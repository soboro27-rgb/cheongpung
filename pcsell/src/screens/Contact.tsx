import { useEffect, useState, type InputHTMLAttributes } from "react";
import { api } from "../api";
import { Chips, Options, Page } from "../components/ui";
import { PRIVACY } from "../config";
import { BANKS, type Application, type Contact as ContactInfo } from "../model";
import { replace } from "../router";
import { clearDraft, setDraft, useDraft } from "../store";

type TextKey = "name" | "phone" | "account" | "holder" | "address";

export default function Contact({ onSent }: { onSent: (app: Application) => void }) {
  const { items, contact } = useDraft();
  const [agreed, setAgreed] = useState(false);
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!items.length && !sending) replace("/cart");
  }, [items.length, sending]);

  const set = (key: keyof ContactInfo, value: string) => setDraft((d) => ({ ...d, contact: { ...d.contact, [key]: value } }));
  const ready =
    agreed &&
    contact.name.trim() &&
    /^0\d{8,10}$/.test(contact.phone.replace(/\D/g, "")) &&
    contact.bank &&
    /^\d{7,20}$/.test(contact.account.replace(/[- ]/g, "")) &&
    (contact.delivery === "self" || (contact.delivery === "pickup" && contact.address.trim().length >= 5));

  const send = async () => {
    setSending(true);
    setError("");
    try {
      const app = await api.submit(items, contact);
      onSent(app);
      replace(`/done/${app.id}`);
      clearDraft();
    } catch (e) {
      setError((e as Error).message);
      setSending(false);
    }
  };

  const field = (key: TextKey, label: string, props: InputHTMLAttributes<HTMLInputElement>) => (
    <>
      <label className="label" htmlFor={key}>{label}</label>
      <input id={key} className="field" value={contact[key]} onChange={(e) => set(key, e.target.value)} {...props} />
    </>
  );

  return (
    <Page footer={
      <>
        {error && <p className="error">{error}</p>}
        <button type="button" className="btn" disabled={!ready || sending} onClick={send}>
          {sending ? "보내는 중이에요…" : "매각 신청하기"}
        </button>
      </>
    }>
      <h1>입금받을 정보를<br />알려주세요</h1>
      <p className="hint">택배를 받아 검수한 뒤 최종 금액을 알려드려요. 승인하시면 아래 계좌로 입금해요.</p>
      <p className="hint">작동 불량이나 심한 외관 파손이 있으면 검수 후 견적 금액이 달라질 수 있어요.</p>
      {field("name", "이름", { maxLength: 50, autoComplete: "name" })}
      {field("phone", "휴대폰 번호", { type: "tel", maxLength: 20, autoComplete: "tel", placeholder: "010-0000-0000" })}

      <p className="label">입금받을 은행</p>
      <Chips choices={BANKS.map((b) => [b, b])} selected={contact.bank} onPick={(bank) => set("bank", bank)} />
      {field("account", "계좌번호", { inputMode: "numeric", maxLength: 30, autoComplete: "off", placeholder: "숫자만 입력해도 돼요" })}
      {field("holder", "예금주 (본인이면 비워 두세요)", { maxLength: 50, placeholder: contact.name })}

      <p className="label">택배는 어떻게 보낼까요?</p>
      <Options selected={contact.delivery} onPick={(v) => set("delivery", v)} choices={[
        ["pickup", "택배를 보내주세요", "적어 주신 주소로 택배를 접수해 드려요"],
        ["self", "직접 보낼게요", "접수 후 안내하는 주소로 발송"],
      ]} />
      {contact.delivery === "pickup" && field("address", "택배를 받을 주소", { maxLength: 200, autoComplete: "street-address", placeholder: "도로명 주소와 상세 주소" })}

      <label className="label" htmlFor="memo">남길 말 (선택)</label>
      <textarea id="memo" className="field" rows={3} maxLength={500} placeholder="예: 평일 오후에 연락 주세요" value={contact.memo}
        onChange={(e) => set("memo", e.target.value)} />

      <label className="agree">
        <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
        <span>개인정보 수집·이용에 동의해요 (필수)</span>
      </label>
      <details className="terms">
        <summary>동의 내용 보기</summary>
        <dl>
          <dt>수집하는 항목</dt><dd>이름, 휴대폰 번호, 입금 계좌(은행·계좌번호·예금주), 신청한 기기 정보, 택배 접수를 선택하면 주소</dd>
          <dt>이용 목적</dt><dd>매입 상담, 택배 접수와 수령 확인, 검수, 대금 입금</dd>
          <dt>보유 기간</dt><dd>{PRIVACY.retention} (법령에 따라 보관이 필요하면 그 기간)</dd>
          <dt>처리하는 회사</dt><dd>{PRIVACY.controller}</dd>
          <dt>택배 접수를 선택한 경우</dt><dd>택배사에 이름, 휴대폰 번호, 주소를 전달해요</dd>
        </dl>
        <p>동의하지 않을 수 있지만, 동의하지 않으면 신청할 수 없어요.</p>
      </details>
    </Page>
  );
}
