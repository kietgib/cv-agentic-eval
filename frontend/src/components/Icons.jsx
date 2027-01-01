const Icon = ({ children, size = 18 }) => (
  <svg
    className="icon"
    width={size}
    height={size}
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.9"
    strokeLinecap="round"
    strokeLinejoin="round"
    aria-hidden="true"
  >
    {children}
  </svg>
);

export const BrandLogo = () => (
  <svg width="26" height="26" viewBox="0 0 64 64" fill="none" aria-hidden="true">
    <rect width="64" height="64" rx="16" fill="#0f6b5c" />
    <path d="M32 12L49 19V31C49 41.8 41.7 51.3 32 54C22.3 51.3 15 41.8 15 31V19L32 12Z" fill="#e3f2ee" />
    <path d="M25.5 32.5L30 37L39.5 27" stroke="#0f6b5c" strokeWidth="4.2" strokeLinecap="round" strokeLinejoin="round" />
  </svg>
);

export const ShieldCheckIcon = ({ size = 20 }) => (
  <Icon size={size}>
    <path d="M12 3l7 3v5c0 5-3.5 9.4-7 10.7C8.5 20.4 5 16 5 11V6l7-3z" />
    <path d="M9 12l2 2 4-4" />
  </Icon>
);

export const CodeIcon = ({ size = 20 }) => (
  <Icon size={size}>
    <path d="M8 9l-4 3 4 3" />
    <path d="M16 9l4 3-4 3" />
    <path d="M13.5 6l-3 12" />
  </Icon>
);

export const SparkIcon = ({ size = 20 }) => (
  <Icon size={size}>
    <path d="M12 3l1.8 4.2L18 9l-4.2 1.8L12 15l-1.8-4.2L6 9l4.2-1.8L12 3z" />
    <path d="M19 15l.9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15z" />
  </Icon>
);

export const UploadIcon = ({ size = 20 }) => (
  <Icon size={size}>
    <path d="M12 15V4" />
    <path d="M8 8l4-4 4 4" />
    <path d="M4 17v2a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-2" />
  </Icon>
);

export const SearchIcon = ({ size = 20 }) => (
  <Icon size={size}>
    <circle cx="11" cy="11" r="7" />
    <path d="M20 20l-3.5-3.5" />
  </Icon>
);

export const ChatIcon = ({ size = 20 }) => (
  <Icon size={size}>
    <path d="M21 12a8 8 0 0 1-8 8H6l-3 2V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8z" />
  </Icon>
);

export const DashboardIcon = () => (
  <Icon>
    <rect x="3" y="3" width="7" height="7" rx="1.5" />
    <rect x="14" y="3" width="7" height="7" rx="1.5" />
    <rect x="3" y="14" width="7" height="7" rx="1.5" />
    <rect x="14" y="14" width="7" height="7" rx="1.5" />
  </Icon>
);

export const BriefcaseIcon = () => (
  <Icon>
    <rect x="3" y="7" width="18" height="13" rx="2" />
    <path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
  </Icon>
);

export const UsersIcon = () => (
  <Icon>
    <circle cx="9" cy="8" r="3.5" />
    <path d="M3 19a6 6 0 0 1 12 0" />
    <circle cx="17" cy="9" r="2.5" />
    <path d="M16 14.5a4.5 4.5 0 0 1 5 4.5" />
  </Icon>
);

export const ChartIcon = () => (
  <Icon>
    <path d="M4 19V5" />
    <path d="M4 19h16" />
    <path d="M8 15v-4" />
    <path d="M13 15V8" />
    <path d="M18 15v-6" />
  </Icon>
);

export const LockIcon = ({ size = 16 }) => (
  <Icon size={size}>
    <rect x="5" y="11" width="14" height="10" rx="2" />
    <path d="M8 11V7a4 4 0 0 1 8 0v4" />
  </Icon>
);
