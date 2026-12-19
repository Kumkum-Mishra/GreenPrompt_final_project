import { ButtonLink } from "@/components/ui/Button";

export default function NotFound() {
  return (
    <div className="container flex flex-col items-start py-24">
      <p className="eyebrow">404</p>
      <h1 className="mt-3 text-4xl font-semibold">This page was not measured.</h1>
      <p className="mt-4 max-w-lg text-ink-2">The address may have changed when the platform was rebuilt. The old analysis page now lives at the Optimizer.</p>
      <div className="mt-8 flex gap-3">
        <ButtonLink href="/optimizer">Open the optimizer</ButtonLink>
        <ButtonLink href="/" variant="secondary">
          Home
        </ButtonLink>
      </div>
    </div>
  );
}
