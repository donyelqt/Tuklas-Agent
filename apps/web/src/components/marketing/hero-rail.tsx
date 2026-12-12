"use client";
import {
  FlowArrow,
  Scales,
  ShieldCheck,
  TerminalWindow,
  TreeStructure,
  Wrench,
} from "@phosphor-icons/react/ssr";
import { useEffect, useState } from "react";
import { rail } from "@/lib/copy";

const FOCUS =
  "focus-visible:outline-2 focus-visible:outline-accent focus-visible:outline-offset-2";
const EASE = "transition-[background-color,border-color,color,opacity] duration-150 ease-[cubic-bezier(.4,0,.2,1)]";

const ICONS = [TreeStructure, FlowArrow, Wrench, Scales, ShieldCheck, TerminalWindow];

export function HeroRail() {
  const [activeId, setActiveId] = useState(rail.items[0]?.href?.slice(1) ?? "");

  const onSelect = (href: string) => {
    setActiveId(href.slice(1));
  };

  useEffect(() => {
    const ids = rail.items
      .map((item) => item.href.slice(1))
      .filter(Boolean);
    if (typeof IntersectionObserver === "undefined" || ids.length === 0) {
      return;
    }

    const ACTIVATION_RATIO = 0.35;
    const observer = new IntersectionObserver(
      () => {
        const line = window.innerHeight * ACTIVATION_RATIO;
        let active = ids[0];
        for (const id of ids) {
          const el = document.getElementById(id);
          if (!el) continue;
          if (el.getBoundingClientRect().top <= line) {
            active = id;
          } else {
            break;
          }
        }
        setActiveId(active);
      },
      { rootMargin: "-30% 0px -60% 0px", threshold: 0 },
    )
    for (const id of ids) {
      const el = document.getElementById(id);
      if (el) observer.observe(el);
    }
    return () => {
      observer.disconnect();
    };
  }, []);

  const activeHref = activeId ? `#${activeId}` : "";

  return (
    <nav aria-label="Section" className="flex w-16 flex-col">
      {rail.items.map((item, index) => {
        const Icon = ICONS[index] ?? TreeStructure;
        const isActive = item.href === activeHref;
        return (
          <a
            key={item.href}
            href={item.href}
            onClick={() => onSelect(item.href)}
            aria-current={isActive ? "page" : undefined}
            aria-label={item.label}
            className={`group relative flex h-16 w-16 flex-col items-center justify-center gap-1 text-ink-5 ${EASE} ${FOCUS} hover:bg-ink-1 hover:text-ink-9 ${
              index > 0 ? "border-t border-ink-4/60" : ""
            } ${isActive ? "border-l-transparent" : "border-l border-ink-4/60"}`}
          >
            <span className="sr-only">{item.label}</span>
            <Icon
              size={14}
              weight="regular"
              aria-hidden="true"
              className="text-ink-7 transition-colors duration-150 group-hover:text-ink-9"
            />
            <span
              aria-hidden="true"
              className="font-mono text-[10px] tracking-[0.16em] text-ink-5 transition-colors duration-150 group-hover:text-ink-9"
            >
              {item.n}
            </span>
            {isActive ? (
              <span
                aria-hidden="true"
                className="absolute inset-y-0 left-0 w-[3px] bg-[linear-gradient(to_bottom,theme(colors.accent),theme(colors.accent-2))]"
              />
            ) : null}
          </a>
        );
      })}
    </nav>
  );
}
