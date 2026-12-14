export default function Layout({ children }: { children: React.ReactNode }) {
  return (<html lang="en"><body style={{ fontFamily: "sans-serif", maxWidth: 700, margin: "auto", padding: 16 }}>{children}</body></html>);
}
