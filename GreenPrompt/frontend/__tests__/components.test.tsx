import { fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import HeroEstimator from "@/components/home/HeroEstimator";
import FigureGallery from "@/components/research/FigureGallery";
import { Segmented } from "@/components/ui/Controls";
import DataTable from "@/components/ui/DataTable";

jest.mock("next/link", () => {
  const Link = ({ href, children, ...rest }: { href: string; children: React.ReactNode }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  );
  return Link;
});

describe("HeroEstimator", () => {
  it("estimates energy and links to the optimizer with the prompt and model", () => {
    render(<HeroEstimator />);
    const link = screen.getByRole("link", { name: /full analysis/i });
    expect(link.getAttribute("href")).toContain("/optimizer?p=Explain");
    expect(link.getAttribute("href")).toContain("m=qwen3");
    expect(screen.getByText(/^\d+ J$/)).toBeInTheDocument();
  });

  it("updates the link as the prompt changes", () => {
    render(<HeroEstimator />);
    fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "What is 2+2?" } });
    expect(screen.getByRole("link", { name: /full analysis/i }).getAttribute("href")).toContain(encodeURIComponent("What is 2+2?"));
  });
});

describe("Segmented", () => {
  function Harness() {
    const [v, setV] = useState<"a" | "b" | "c">("a");
    return (
      <Segmented
        label="Task"
        value={v}
        onChange={setV}
        options={[
          { value: "a", label: "Alpha" },
          { value: "b", label: "Beta" },
          { value: "c", label: "Gamma" },
        ]}
      />
    );
  }

  it("is a radio group with one tab stop and arrow-key navigation", () => {
    render(<Harness />);
    const radios = screen.getAllByRole("radio");
    expect(radios.map((r) => r.getAttribute("tabindex"))).toEqual(["0", "-1", "-1"]);
    fireEvent.keyDown(radios[0], { key: "ArrowRight" });
    expect(screen.getByRole("radio", { name: "Beta" })).toHaveAttribute("aria-checked", "true");
    expect(document.activeElement).toBe(screen.getByRole("radio", { name: "Beta" }));
    fireEvent.keyDown(screen.getByRole("radio", { name: "Beta" }), { key: "ArrowLeft" });
    fireEvent.keyDown(screen.getByRole("radio", { name: "Alpha" }), { key: "ArrowLeft" });
    expect(screen.getByRole("radio", { name: "Gamma" })).toHaveAttribute("aria-checked", "true");
  });
});

describe("DataTable", () => {
  const rows = [
    { id: "x", v: 3 },
    { id: "y", v: 1 },
    { id: "z", v: 2 },
  ];
  it("sorts by a column and reports aria-sort", () => {
    render(
      <DataTable
        rows={rows}
        rowKey={(r) => r.id}
        columns={[
          { key: "id", header: "Id", render: (r) => r.id },
          { key: "v", header: "Value", sortValue: (r) => r.v, render: (r) => r.v, numeric: true },
        ]}
      />
    );
    const firstCol = () => screen.getAllByRole("row").slice(1).map((r) => within(r).getAllByRole("cell")[0].textContent);
    expect(firstCol()).toEqual(["x", "y", "z"]);
    fireEvent.click(screen.getByRole("button", { name: /value/i }));
    expect(firstCol()).toEqual(["y", "z", "x"]);
    expect(screen.getByRole("columnheader", { name: /value/i })).toHaveAttribute("aria-sort", "ascending");
    fireEvent.click(screen.getByRole("button", { name: /value/i }));
    expect(firstCol()).toEqual(["x", "z", "y"]);
  });
});

describe("FigureGallery", () => {
  it("opens a dialog, focuses close, and returns focus on Escape", () => {
    render(<FigureGallery figures={[{ src: "/f.png", title: "Regime map", caption: "Net saving" } as never]} />);
    const trigger = screen.getByRole("button", { name: /enlarge figure: regime map/i });
    trigger.focus();
    fireEvent.click(trigger);
    expect(screen.getByRole("dialog", { name: "Regime map" })).toBeInTheDocument();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Close" }));
    expect(document.body.style.overflow).toBe("hidden");
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(document.activeElement).toBe(trigger);
    expect(document.body.style.overflow).toBe("");
  });
});
