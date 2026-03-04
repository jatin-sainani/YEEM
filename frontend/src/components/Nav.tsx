import { Link, useLocation } from "react-router-dom";

type NavProps = {
  onLogout: () => void;
};

const navItems = [
  { to: "/", label: "Dashboard" },
  { to: "/imports", label: "Imports" },
  { to: "/transactions", label: "Transactions" },
  { to: "/splits", label: "Splits" },
  { to: "/reports", label: "Reports" },
  { to: "/backup", label: "Backup" },
];

export function Nav({ onLogout }: NavProps) {
  const location = useLocation();
  return (
    <header className="top-nav">
      <h1>YEEM</h1>
      <nav>
        {navItems.map((item) => (
          <Link
            key={item.to}
            to={item.to}
            className={location.pathname === item.to ? "active" : ""}
          >
            {item.label}
          </Link>
        ))}
      </nav>
      <button className="ghost-btn" onClick={onLogout}>
        Lock
      </button>
    </header>
  );
}

