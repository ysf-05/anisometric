import { useEffect, useRef, useState } from "react";

const steps = [
  ["discover-objective", "Objective"],
  ["discover-materials", "Materials"],
  ["discover-screen", "Screen"],
  ["discover-shortlist", "Shortlist"],
] as const;

export function DiscoverySteps() {
  const nav = useRef<HTMLElement>(null);
  const [current, setCurrent] = useState(0);
  useEffect(() => {
    const bar = nav.current!;
    const stages = steps.map(([id]) => document.getElementById(id));
    let frame = 0;
    function read() {
      frame = 0;
      const edge = bar.getBoundingClientRect().bottom + 36;
      const atEnd =
        window.scrollY + window.innerHeight >=
        document.documentElement.scrollHeight - 2;
      const index = stages.reduce(
        (n, el, i) => (el && el.getBoundingClientRect().top <= edge ? i : n),
        0,
      );
      setCurrent(atEnd ? steps.length - 1 : index);
    }
    function schedule() {
      if (!frame) frame = requestAnimationFrame(read);
    }
    const observer = new ResizeObserver(schedule);
    for (const el of stages) if (el) observer.observe(el);
    window.addEventListener("scroll", schedule, { passive: true });
    window.addEventListener("resize", schedule);
    read();
    return () => {
      observer.disconnect();
      window.removeEventListener("scroll", schedule);
      window.removeEventListener("resize", schedule);
      cancelAnimationFrame(frame);
    };
  }, []);
  return (
    <nav ref={nav} className="stage-nav" aria-label="Discovery steps">
      {steps.map(([id, label], i) => (
        <a
          key={id}
          href={"#" + id}
          aria-current={i === current ? "location" : undefined}
          onClick={(event) => {
            event.preventDefault();
            const stage = document.getElementById(id);
            if (!stage) return;
            stage.tabIndex = -1;
            stage.focus({ preventScroll: true });
            const reduced =
              window.matchMedia("(prefers-reduced-motion: reduce)").matches ||
              stage.closest('main[data-motion="off"]');
            stage.scrollIntoView({
              behavior: reduced ? "instant" : "smooth",
              block: "start",
            });
          }}
        >
          <span>{i + 1}</span>
          {label}
        </a>
      ))}
    </nav>
  );
}
