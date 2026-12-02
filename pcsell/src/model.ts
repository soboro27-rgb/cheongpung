export interface Item {
  id: string;
  quantity: number;
  category?: string;
  manufacturer?: string;
  model_name?: string;
  /** 브랜드 데스크톱 크기 (미들·슬림) */
  form?: string;
  /** 브랜드 데스크톱 모델명을 직접 입력하는 중 */
  typed?: boolean;
  cpu_spec?: string;
  memory_spec?: string;
  storage_spec?: string;
  wipe?: WipeKey;
  has_adapter?: string;
  condition?: string;
  memo?: string;
}

export interface Contact {
  name: string;
  phone: string;
  bank: string;
  /** 계좌번호는 휴대폰에 저장하지 않는다 (store.ts) */
  account: string;
  holder: string;
  /** self: 직접 발송, pickup: 주소로 택배 접수 요청 */
  delivery: string;
  address: string;
  memo: string;
}

export interface Shipping {
  name: string;
  phone: string;
  address: string;
  note: string;
}

export interface Estimate {
  price: number | null;
  guide: string;
}

export interface Application {
  id: number;
  title: string;
  status: string;
  status_label: string;
  date: string;
  count: number;
  estimate: number;
  pending: number;
  items: { name: string; quantity: number; amount: number | null }[];
  delivery: string;
  courier: string;
  /** 은행 + 계좌 끝 4자리 */
  account: string;
  payout: number | null;
  /** 검수 의견 */
  note: string;
}

export type Choice = [value: string, title: string, desc?: string];

export const KINDS: Choice[] = [
  ["노트북", "노트북", "접어서 들고 다니는 PC"],
  ["브랜드PC", "브랜드 데스크톱", "삼성·LG·HP·DELL 같은 완제품 본체"],
  ["조립PC", "조립 데스크톱", "부품을 골라 조립한 본체"],
  ["모니터", "모니터", "화면만 따로"],
];
export const MORE_KINDS: Choice[] = ["서버", "태블릿", "모바일", "프린터", "복합기", "기타전산기기"].map((k) => [k, k]);

const STEPS: Record<string, string[]> = {
  노트북: ["maker", "model", "cpu", "memory", "storage", "wipe", "adapter", "condition", "quantity"],
  브랜드PC: ["maker", "body", "memory", "storage", "wipe", "condition", "quantity"],
  조립PC: ["cpu", "memory", "storage", "wipe", "condition", "quantity"],
  모니터: ["maker", "size", "condition", "quantity"],
  서버: ["maker", "model", "cpu", "memory", "storage", "wipe", "condition", "quantity"],
  태블릿: ["maker", "model", "storage", "wipe", "condition", "quantity"],
  모바일: ["maker", "model", "storage", "wipe", "condition", "quantity"],
  프린터: ["maker", "model", "condition", "quantity"],
  복합기: ["maker", "model", "condition", "quantity"],
  기타전산기기: ["model", "condition", "quantity"],
};

/** 이 기기에 물어볼 질문 순서. 저장장치가 없으면 데이터 처리는 묻지 않는다 */
export function stepsOf(item: Item): string[] {
  const steps = STEPS[item.category ?? ""] ?? [];
  return ["kind", ...steps.filter((s) => !(s === "wipe" && item.storage_spec === "없음"))];
}

// 서버(miniapp_router.py)의 목록과 같아야 한다
export const BANKS = ["국민", "신한", "우리", "하나", "농협", "기업", "카카오뱅크", "토스뱅크", "케이뱅크", "새마을금고", "신협",
  "우체국", "수협", "SC제일", "씨티", "부산", "대구(iM뱅크)", "경남", "광주", "전북", "제주", "산업"];

export const MAKERS = ["삼성", "LG", "HP", "DELL", "레노버", "애플", "기타"];
export const BODY_MAKERS = ["삼성", "LG", "HP", "DELL"];

export type WipeKey = "destroy" | "erase" | "shredded" | "erased" | "consult";

/** 저장장치 처리: done = 이미 한 처리(데이터삭제 값), request = 업체에 요청하는 내용 */
export const WIPES: Record<WipeKey, { title: string; desc?: string; done: string; request: string }> = {
  destroy: { title: "파쇄(폐기)해 주세요", desc: "저장장치를 물리적으로 파쇄", done: "", request: "파쇄(폐기) 요청" },
  erase: { title: "데이터를 삭제해 주세요", desc: "삭제 프로그램(블랑코)으로 완전 삭제", done: "", request: "데이터 삭제(블랑코) 요청" },
  shredded: { title: "이미 파쇄했어요", done: "파쇄", request: "" },
  erased: { title: "이미 삭제했어요", desc: "블랑코 등으로 삭제 완료", done: "블랑코", request: "" },
  consult: { title: "상담하고 정할게요", done: "", request: "처리 방법 상담 요청" },
};

export const CONDITIONS: Choice[] = [
  ["상", "정상 작동, 깨끗해요", "흠집이 거의 없어요"],
  ["중", "작동은 하고 사용감이 있어요", "흠집·변색 정도"],
  ["하", "고장이나 파손이 있어요", "전원 불량, 화면 깨짐 등"],
];

export const newItem = (): Item => ({ id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`, quantity: 1 });

export const won = (n: number) => `${n.toLocaleString("ko-KR")}원`;

export const amountText = (a: Application) =>
  a.estimate ? `가견적 ${won(a.estimate)}${a.pending ? " + 미산정" : ""}` : "검수 후 산정";

export const itemTitle = (i: Item) =>
  [i.category, i.model_name || [i.manufacturer, i.cpu_spec].filter(Boolean).join(" ")].filter(Boolean).join(" · ");

export const itemSpec = (i: Item) =>
  [
    i.model_name && i.cpu_spec,
    i.memory_spec && `메모리 ${i.memory_spec}`,
    i.storage_spec && `저장 ${i.storage_spec}`,
    i.wipe && i.storage_spec !== "없음" && WIPES[i.wipe].title,
    i.has_adapter && `어댑터 ${i.has_adapter}`,
    `상태 ${i.condition ?? "중"}`,
  ]
    .filter(Boolean)
    .join(" · ");

const spec = (i: Item) => ({
  category: i.category ?? "",
  model_name: i.model_name ?? "",
  manufacturer: i.manufacturer ?? "",
  cpu_spec: i.cpu_spec ?? "",
  memory_spec: i.memory_spec ?? "",
});

export const estimatePayload = spec;

export function applicationPayload(item: Item) {
  const wipe = item.wipe && item.storage_spec !== "없음" ? WIPES[item.wipe] : null;
  return {
    ...spec(item),
    storage_spec: item.storage_spec ?? "",
    data_wiped: wipe?.done ?? "",
    has_adapter: item.has_adapter ?? "",
    condition: item.condition ?? "중",
    quantity: item.quantity,
    description: [wipe?.request && `저장장치: ${wipe.request}`, item.memo?.trim()].filter(Boolean).join(" / "),
  };
}
