const IST = "Asia/Kolkata";

export const clock = (value: string | number) =>
  new Date(value).toLocaleTimeString("en-IN", {
    timeZone: IST, hour: "2-digit", minute: "2-digit", hour12: false,
  });

export const day = (value: string | number) =>
  new Date(value).toLocaleDateString("en-IN", { timeZone: IST, day: "numeric", month: "short" });

export const dayClock = (value: string | number) => `${day(value)} ${clock(value)} IST`;

export const price = (crore: number | null | undefined) =>
  crore == null ? "Not listed" : crore >= 1 ? `Rs ${crore} cr` : `Rs ${Math.round(crore * 100)} lakh`;

export const compact = (n: number) => n.toLocaleString("en-IN");
