import { useSyncExternalStore } from "react";
import { newItem, type Contact, type Item } from "./model";
import { go } from "./router";

/** 작성 중인 신청. 앱을 닫아도 이어서 쓸 수 있게 휴대폰에 저장한다 */
export interface Draft {
  items: Item[];
  current: Item | null;
  contact: Contact;
}

const KEY = "pcsell_draft_v1";
const emptyContact = (): Contact => ({ name: "", phone: "", bank: "", account: "", holder: "", delivery: "", address: "", memo: "" });
const empty = (): Draft => ({ items: [], current: null, contact: emptyContact() });

function load(): Draft {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "null") as Draft | null;
    if (saved && Array.isArray(saved.items)) return { ...saved, contact: { ...emptyContact(), ...saved.contact } };
  } catch {
    /* 저장된 내용을 읽지 못하면 새로 시작 */
  }
  return empty();
}

let draft = load();
const listeners = new Set<() => void>();

export function setDraft(update: (d: Draft) => Draft) {
  draft = update(draft);
  try {
    // 계좌번호는 휴대폰에 남기지 않는다
    localStorage.setItem(KEY, JSON.stringify({ ...draft, contact: { ...draft.contact, account: "" } }));
  } catch {
    /* 저장 공간을 쓸 수 없어도 이번 작성은 계속 */
  }
  listeners.forEach((f) => f());
}

export const clearDraft = () => setDraft(empty);

export function useDraft() {
  return useSyncExternalStore(
    (f) => {
      listeners.add(f);
      return () => listeners.delete(f);
    },
    () => draft,
  );
}

/** 새 기기의 첫 질문으로 */
export function startItem() {
  const item = newItem();
  setDraft((d) => ({ ...d, current: item }));
  go(`/q/${item.id}/0`);
}
