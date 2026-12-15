import "./globals.css";
export const metadata = { title: "Stress Lab — Servidor bajo estrés" };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (<html lang="es"><body>{children}</body></html>);
}
