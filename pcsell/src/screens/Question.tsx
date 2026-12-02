import { useEffect, useState, type ReactNode } from "react";
import { api } from "../api";
import { Chips, Options, Page } from "../components/ui";
import {
  BODY_MAKERS, CONDITIONS, KINDS, MAKERS, MORE_KINDS, WIPES, stepsOf,
  type Choice, type Item, type WipeKey,
} from "../model";
import { go, replace } from "../router";
import { setDraft, useDraft } from "../store";

interface StepProps {
  item: Item;
  progress: number;
  /** 작성 중인 값만 저장 */
  patch: (p: Partial<Item>) => void;
  /** 값을 저장하고 다음 질문으로 */
  answer: (p: Partial<Item>) => void;
}

export default function Question({ id, n }: { id: string; n: number }) {
  const draft = useDraft();
  const item = draft.current?.id === id ? draft.current : draft.items.find((i) => i.id === id);

  useEffect(() => {
    if (!item) replace(draft.items.length ? "/cart" : "/");
  }, [item, draft.items.length]);
  if (!item) return null;

  const steps = stepsOf(item);
  const index = Math.min(n, steps.length - 1);
  const patch = (p: Partial<Item>) => setDraft((d) => ({ ...d, current: { ...item, ...p } }));
  const answer = (p: Partial<Item>) => {
    let next: Item = { ...item, ...p };
    // 종류를 바꾸면 그 전에 답한 사양은 버린다
    if (p.category && p.category !== item.category) next = { id: item.id, quantity: item.quantity, category: p.category };
    const list = stepsOf(next);
    if (index + 1 < list.length) {
      setDraft((d) => ({ ...d, current: next }));
      go(`/q/${id}/${index + 1}`);
      return;
    }
    setDraft((d) => ({
      ...d,
      current: next,
      items: d.items.some((i) => i.id === id) ? d.items.map((i) => (i.id === id ? next : i)) : [...d.items, next],
    }));
    go("/cart");
  };

  const View = VIEWS[steps[index]] ?? Kind;
  const progress = Math.round(((index + 1) / Math.max(steps.length, 7)) * 100);
  return <View item={item} progress={progress} patch={patch} answer={answer} />;
}

const Title = ({ children, hint }: { children: ReactNode; hint?: string }) => (
  <>
    <h1>{children}</h1>
    {hint && <p className="hint">{hint}</p>}
  </>
);

const Skip = ({ onClick, label = "모르겠어요" }: { onClick: () => void; label?: string }) => (
  <button type="button" className="link" onClick={onClick}>{label}</button>
);

function Kind({ item, progress, answer }: StepProps) {
  const [more, setMore] = useState(() => MORE_KINDS.some(([v]) => v === item.category));
  const pick = (category: string) => answer({ category });
  return (
    <Page progress={progress}>
      <Title>어떤 기기를<br />파시나요?</Title>
      <Options choices={KINDS} selected={item.category} onPick={pick} />
      {more ? <Options choices={MORE_KINDS} selected={item.category} onPick={pick} /> : <Skip label="다른 기기예요" onClick={() => setMore(true)} />}
    </Page>
  );
}

function Maker({ item, progress, answer }: StepProps) {
  const pick = (manufacturer: string) =>
    answer(item.manufacturer === manufacturer ? {} : { manufacturer, model_name: "", form: undefined, typed: false });
  return (
    <Page progress={progress} footer={<Skip onClick={() => pick("")} />}>
      <Title>제조사가<br />어디예요?</Title>
      <Chips choices={MAKERS.map((m) => [m, m])} selected={item.manufacturer} onPick={pick} />
    </Page>
  );
}

function TextQuestion({ item, progress, patch, answer, title, hint, placeholder }:
  StepProps & { title: ReactNode; hint: string; placeholder: string }) {
  const value = item.model_name ?? "";
  return (
    <Page progress={progress} footer={
      <>
        <button type="button" className="btn" disabled={!value.trim()} onClick={() => answer({ model_name: value.trim() })}>다음</button>
        <Skip onClick={() => answer({ model_name: "" })} />
      </>
    }>
      <Title hint={hint}>{title}</Title>
      <input className="field" maxLength={100} placeholder={placeholder} value={value} autoComplete="off"
        onChange={(e) => patch({ model_name: e.target.value })} />
    </Page>
  );
}

function Model(props: StepProps) {
  const laptop = props.item.category === "노트북";
  return (
    <TextQuestion {...props} title={<>모델이<br />뭐예요?</>}
      hint={laptop ? "바닥면 스티커의 모델명을 적어 주세요." : "제품에 적힌 모델명을 적어 주세요."}
      placeholder={laptop ? "예: NT950XDA, 15Z90P" : "모델명"} />
  );
}

function Body(props: StepProps) {
  const { item, progress, patch, answer } = props;
  const maker = item.manufacturer ?? "";
  const picking = BODY_MAKERS.includes(maker) && !item.typed;
  const [gens, setGens] = useState<string[] | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!picking) return;
    let alive = true;
    api.bodies(`${maker} 미들`)
      .then((names) => alive && setGens(names.map((x) => x.match(/(\d+)세대/)?.[1] ?? "").filter(Boolean)))
      .catch((e: Error) => alive && setError(e.message));
    return () => { alive = false; };
  }, [maker, picking]);

  if (!picking) {
    return (
      <TextQuestion {...props} title={<>모델이<br />뭐예요?</>} hint="본체에 적힌 모델명을 적어 주세요. 세대를 알면 함께 적어 주세요."
        placeholder="예: OptiPlex 3060, 삼성 미들 11세대" />
    );
  }
  const selected = item.model_name?.match(/(\d+)세대/)?.[1];
  const pickGen = (gen: string) =>
    answer({ model_name: [maker, item.form, gen && `${gen}세대`].filter(Boolean).join(" ") });
  return (
    <Page progress={progress} footer={<Skip label="모델명을 직접 입력할게요" onClick={() => patch({ typed: true, model_name: "" })} />}>
      <Title>본체가<br />어떤 모델이에요?</Title>
      <p className="label">크기</p>
      <Chips choices={[["미들", "미들\n(큰 것)"], ["슬림", "슬림\n(얇은 것)"], ["", "모르겠어요"]]} selected={item.form}
        onPick={(form) => patch({ form })} />
      <p className="label">CPU 세대</p>
      <p className="hint">본체 스티커의 CPU가 i5-11400 이면 11세대예요.</p>
      {error && <p className="error">{error}</p>}
      {!error && !gens && <p className="hint">불러오는 중이에요…</p>}
      {gens && <Chips choices={[...gens.map((g): Choice => [g, `${g}세대`]), ["", "모르겠어요"]]} selected={selected} onPick={pickGen} />}
    </Page>
  );
}

function Cpu(props: StepProps) {
  return props.item.category === "노트북" ? <LaptopCpu {...props} /> : <DesktopCpu {...props} />;
}

function DesktopCpu({ item, progress, patch, answer }: StepProps) {
  const value = item.cpu_spec ?? "";
  // 처음에는 전체 목록, 글자를 치면 검색
  const [query, setQuery] = useState("");
  const [found, setFound] = useState<{ name: string; group: string }[]>([]);
  const category = item.category ?? "";

  useEffect(() => {
    let alive = true;
    const timer = setTimeout(() => {
      api.cpus(category, query.trim()).then((list) => alive && setFound(list)).catch(() => alive && setFound([]));
    }, 200);
    return () => { alive = false; clearTimeout(timer); };
  }, [category, query]);

  return (
    <Page progress={progress} footer={
      <>
        <button type="button" className="btn" disabled={!value.trim()} onClick={() => answer({ cpu_spec: value.trim() })}>다음</button>
        <Skip onClick={() => answer({ cpu_spec: "" })} />
      </>
    }>
      <Title hint="번호만 적어도 돼요. 예: 9400">CPU가<br />뭐예요?</Title>
      <input className="field" maxLength={100} placeholder="CPU 검색 또는 입력" value={value} autoComplete="off"
        onChange={(e) => { patch({ cpu_spec: e.target.value }); setQuery(e.target.value); }} />
      <div className="results">
        {found.map((c, i) => (
          <div key={c.name}>
            {c.group && c.group !== found[i - 1]?.group && <p className="group">{c.group}</p>}
            <button type="button" onClick={() => answer({ cpu_spec: c.name })}>{c.name}</button>
          </div>
        ))}
      </div>
    </Page>
  );
}

const gradeOf = (name: string) => (/^i\d/.test(name) ? name.split(" ")[0] : "최신 Core·Ultra");

/** 노트북은 CPU 모델 대신 등급과 세대를 고른다 */
function LaptopCpu({ item, progress, answer }: StepProps) {
  const [list, setList] = useState<string[] | null>(null);
  const [error, setError] = useState("");
  const [grade, setGrade] = useState(() => (item.cpu_spec ? gradeOf(item.cpu_spec) : ""));

  useEffect(() => {
    let alive = true;
    api.cpus("노트북", "")
      .then((r) => alive && setList(r.map((c) => c.name)))
      .catch((e: Error) => alive && setError(e.message));
    return () => { alive = false; };
  }, []);

  const grades = [...new Set((list ?? []).map(gradeOf))].sort(
    (a, b) => Number(!a.startsWith("i")) - Number(!b.startsWith("i")) || a.localeCompare(b),
  );
  return (
    <Page progress={progress} footer={<Skip onClick={() => answer({ cpu_spec: "" })} />}>
      <Title hint="스티커에 i5-1135G7 이라고 되어 있으면 i5, 11세대예요.">CPU가<br />뭐예요?</Title>
      {error && <p className="error">{error}</p>}
      {!error && !list && <p className="hint">불러오는 중이에요…</p>}
      {list && (
        <>
          <p className="label">등급</p>
          <Chips choices={grades.map((g) => [g, g])} selected={grade} onPick={setGrade} />
        </>
      )}
      {list && grade && (
        <>
          <p className="label">{grade.startsWith("i") ? "세대" : "종류"}</p>
          <Chips choices={list.filter((x) => gradeOf(x) === grade).map((x) => [x, grade.startsWith("i") ? x.split(" ")[1] : x])}
            selected={item.cpu_spec} onPick={(cpu_spec) => answer({ cpu_spec })} />
        </>
      )}
    </Page>
  );
}

/** 정해진 보기 + 직접 입력 */
function SpecQuestion({ item, progress, answer, field, title, example, choices }:
  StepProps & { field: "memory_spec" | "storage_spec"; title: ReactNode; example: string; choices: Choice[] }) {
  const saved = item[field] ?? "";
  const [text, setText] = useState(() => (choices.some(([v]) => v === saved) ? "" : saved));
  return (
    <Page progress={progress} footer={
      <>
        <button type="button" className="btn" disabled={!text.trim()} onClick={() => answer({ [field]: text.trim() })}>다음</button>
        <Skip onClick={() => answer({ [field]: "" })} />
      </>
    }>
      <Title>{title}</Title>
      <Chips choices={choices} selected={saved} onPick={(v) => answer({ [field]: v })} />
      <input className="field" maxLength={100} placeholder={`직접 입력 (예: ${example})`} value={text} autoComplete="off"
        onChange={(e) => setText(e.target.value)} />
    </Page>
  );
}

const Memory = (p: StepProps) => (
  <SpecQuestion {...p} field="memory_spec" title={<>메모리(RAM)는<br />얼마예요?</>} example="8GB x 2"
    choices={["4GB", "8GB", "16GB", "32GB", "64GB"].map((v) => [v, v])} />
);

const Storage = (p: StepProps) => (
  <SpecQuestion {...p} field="storage_spec" title={<>저장장치는<br />뭐가 들어 있어요?</>} example="SSD 512GB + HDD 1TB"
    choices={[...["SSD 128GB", "SSD 256GB", "SSD 512GB", "SSD 1TB", "HDD", "SSD+HDD"].map((v): Choice => [v, v]), ["없음", "없어요"]]} />
);

function Wipe({ item, progress, answer }: StepProps) {
  return (
    <Page progress={progress}>
      <Title>저장장치 데이터는<br />어떻게 할까요?</Title>
      <Options choices={Object.entries(WIPES).map(([k, w]) => [k, w.title, w.desc])} selected={item.wipe}
        onPick={(wipe) => answer({ wipe: wipe as WipeKey })} />
    </Page>
  );
}

function Adapter({ item, progress, answer }: StepProps) {
  return (
    <Page progress={progress}>
      <Title>충전 어댑터도<br />함께 있나요?</Title>
      <Options choices={[["있음", "있어요"], ["없음", "없어요"]]} selected={item.has_adapter}
        onPick={(has_adapter) => answer({ has_adapter })} />
    </Page>
  );
}

function Size({ item, progress, answer }: StepProps) {
  const [text, setText] = useState("");
  const maker = item.manufacturer && item.manufacturer !== "기타" ? `${item.manufacturer} ` : "";
  const pick = (inch: string) => answer({ model_name: inch ? `${maker}${inch}인치` : "" });
  const valid = Number(text) >= 15 && Number(text) <= 60;
  return (
    <Page progress={progress} footer={
      <>
        <button type="button" className="btn" disabled={!valid} onClick={() => pick(text)}>다음</button>
        <Skip onClick={() => pick("")} />
      </>
    }>
      <Title>화면 크기가<br />몇 인치예요?</Title>
      <Chips choices={["19", "22", "23", "24", "27", "32"].map((v) => [v, `${v}인치`])}
        selected={item.model_name?.match(/(\d+)인치/)?.[1]} onPick={pick} />
      <input className="field" type="number" inputMode="numeric" placeholder="직접 입력 (숫자만)" value={text}
        onChange={(e) => setText(e.target.value)} />
    </Page>
  );
}

function Condition({ item, progress, answer }: StepProps) {
  return (
    <Page progress={progress}>
      <Title>상태는<br />어떤가요?</Title>
      <p className="hint">작동 불량이나 심한 외관 파손이 있으면 검수 후 견적 금액이 달라질 수 있어요.</p>
      <Options choices={CONDITIONS} selected={item.condition} onPick={(condition) => answer({ condition })} />
    </Page>
  );
}

function Quantity({ item, progress, patch, answer }: StepProps) {
  const [text, setText] = useState(String(item.quantity));
  const set = (value: number) => {
    const quantity = Math.min(999, Math.max(1, Math.floor(value) || 1));
    patch({ quantity });
    return quantity;
  };
  return (
    <Page progress={progress} footer={<button type="button" className="btn" onClick={() => answer({})}>가견적 보기</button>}>
      <Title>같은 제품이<br />몇 대예요?</Title>
      <div className="stepper">
        <button type="button" aria-label="한 대 줄이기" onClick={() => setText(String(set(item.quantity - 1)))}>−</button>
        <input type="number" inputMode="numeric" aria-label="수량" value={text}
          onChange={(e) => { setText(e.target.value); set(Number(e.target.value)); }} onBlur={() => setText(String(item.quantity))} />
        <button type="button" aria-label="한 대 늘리기" onClick={() => setText(String(set(item.quantity + 1)))}>+</button>
      </div>
      <p className="label">알려주실 점 (선택)</p>
      <input className="field" maxLength={200} placeholder="예: 배터리 불량" value={item.memo ?? ""}
        onChange={(e) => patch({ memo: e.target.value })} />
    </Page>
  );
}

const VIEWS: Record<string, (p: StepProps) => ReactNode> = {
  kind: Kind, maker: Maker, model: Model, body: Body, cpu: Cpu, memory: Memory, storage: Storage,
  wipe: Wipe, adapter: Adapter, size: Size, condition: Condition, quantity: Quantity,
};
