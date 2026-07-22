import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { axe } from "vitest-axe";

import { ArenaView } from "@/components/arena-view";
import { DashboardView } from "@/components/dashboard-view";
import { DecisionsView } from "@/components/decisions-view";
import { EvidenceView } from "@/components/evidence-view";
import { RecorderView } from "@/components/recorder-view";
import { DETERMINISTIC_SYNTHETIC_FIXTURE } from "@/lib/fixture";

describe("FounderLoop deterministic review UI", () => {
  it("renders the dashboard and completes the keyboard-accessible Investigate interaction", async () => {
    const user = userEvent.setup();
    render(<DashboardView snapshot={DETERMINISTIC_SYNTHETIC_FIXTURE} />);

    expect(screen.getByRole("heading", { name: "Turn product signals into bounded decisions." })).toBeInTheDocument();
    expect(screen.getByText("DEMO DATA · DETERMINISTIC SYNTHETIC FIXTURE")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Investigate active anomaly" }));

    const dialog = screen.getByRole("dialog", { name: "Evidence bundle prepared" });
    expect(within(dialog).getByText("14 supporting signals linked")).toBeInTheDocument();
    expect(within(dialog).getByRole("status")).toHaveTextContent("Investigation ready");
    expect(within(dialog).getByRole("link", { name: /Review evidence graph/ })).toHaveAttribute("href", "/evidence");

    await user.keyboard("{Escape}");
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  });

  it("provides equivalent graph/list evidence selection and provenance detail", async () => {
    const user = userEvent.setup();
    render(<EvidenceView snapshot={DETERMINISTIC_SYNTHETIC_FIXTURE} />);

    await user.click(screen.getByRole("tab", { name: "Accessible list" }));
    await user.click(screen.getByRole("button", { name: /Bounded-action insight/ }));

    const inspector = screen.getByRole("complementary", { name: "Evidence inspector" });
    expect(within(inspector).getByRole("heading", { name: "Bounded-action insight" })).toBeInTheDocument();
    expect(within(inspector).getByText("Redacted and pseudonymous")).toBeInTheDocument();
    expect(screen.getAllByText("SUPPORTS").length).toBeGreaterThan(0);
  });

  it("renders exactly three arena variants and the frozen DR-001 result", () => {
    render(<ArenaView snapshot={DETERMINISTIC_SYNTHETIC_FIXTURE} />);

    expect(screen.getAllByRole("article")).toHaveLength(3);
    expect(screen.getByText("+16 percentage points")).toBeInTheDocument();
    expect(screen.getByText("4%")).toBeInTheDocument();
    expect(screen.getAllByText("$0.39 USD").length).toBeGreaterThan(0);
    expect(screen.getByText("Selected variant C")).toBeInTheDocument();
    expect(screen.getByText(/5% staged rollout/)).toBeInTheDocument();
  });

  it("preserves causal order and exposes selected flight span details", async () => {
    const user = userEvent.setup();
    render(<RecorderView snapshot={DETERMINISTIC_SYNTHETIC_FIXTURE} />);

    await user.click(screen.getByRole("button", { name: /Tool proposal/ }));
    const inspector = screen.getByRole("complementary", { name: "Selected span details" });
    expect(within(inspector).getByRole("heading", { name: "Tool proposal" })).toBeInTheDocument();
    expect(within(inspector).getByText("$0.00 USD")).toBeInTheDocument();
    expect(screen.getByText(/Intent → Retrieval → Model → Tool proposal/)).toBeInTheDocument();
  });

  it("keeps verdict and selected variant separate and opens decision detail", async () => {
    const user = userEvent.setup();
    render(<DecisionsView snapshot={DETERMINISTIC_SYNTHETIC_FIXTURE} />);

    expect(screen.getByText("Ledger chain verified")).toBeInTheDocument();
    const firstRow = screen.getByRole("row", { name: /DEC-000047/ });
    expect(within(firstRow).getByText("ITERATE")).toBeInTheDocument();
    expect(within(firstRow).getByText("C")).toBeInTheDocument();
    await user.click(within(firstRow).getByRole("button", { name: /View detail/ }));

    const dialog = screen.getByRole("dialog", { name: "DEC-000047" });
    expect(within(dialog).getByText("5% rollout · human approval · fallback B · max 5 steps")).toBeInTheDocument();
    expect(within(dialog).getByText("sha256:84cc…f031")).toBeInTheDocument();
  });

  const accessibilityCases = [
    ["dashboard", DashboardView],
    ["evidence", EvidenceView],
    ["arena", ArenaView],
    ["recorder", RecorderView],
    ["decisions", DecisionsView]
  ] as const;

  it.each(accessibilityCases)("has no serious or critical axe violations in the %s view", async (_name, View) => {
    const { container } = render(<View snapshot={DETERMINISTIC_SYNTHETIC_FIXTURE} />);
    const results = await axe(container, { rules: { region: { enabled: false } } });
    const material = results.violations.filter((violation) => violation.impact === "serious" || violation.impact === "critical");
    expect(material).toHaveLength(0);
  });
});
