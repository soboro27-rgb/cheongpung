import type { ReactNode } from "react";
import type { Choice } from "../model";

/** 질문 한 화면: 본문 + 아래에 고정되는 버튼 영역. 상단 내비게이션은 토스가 그린다 */
export function Page({ children, footer, progress }: { children: ReactNode; footer?: ReactNode; progress?: number }) {
  return (
    <div className="page canvas">
      {progress !== undefined && (
        <div className="progress" role="progressbar" aria-valuenow={progress}>
          <i style={{ width: `${progress}%` }} />
        </div>
      )}
      <main className="body">{children}</main>
      {footer && <footer className="foot">{footer}</footer>}
    </div>
  );
}

interface PickProps {
  choices: Choice[];
  selected?: string;
  onPick: (value: string) => void;
}

export function Options({ choices, selected, onPick }: PickProps) {
  return (
    <div className="list">
      {choices.map(([value, title, desc]) => (
        <button type="button" key={value} className={`opt${value === selected ? " on" : ""}`} onClick={() => onPick(value)}>
          {title}
          {desc && <small>{desc}</small>}
        </button>
      ))}
    </div>
  );
}

export function Chips({ choices, selected, onPick }: PickProps) {
  return (
    <div className="chips">
      {choices.map(([value, title]) => (
        <button type="button" key={value} className={`chip${value === selected ? " on" : ""}`} onClick={() => onPick(value)}>
          {title}
        </button>
      ))}
    </div>
  );
}
