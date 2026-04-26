export const toNumber = (value: string | number | null | undefined): number => {
  if (value === null || value === undefined || value === "") return 0;
  const num = Number(value);
  return Number.isFinite(num) ? num : 0;
};

export const formatAmount = (value: string | number | null | undefined): string => {
  if (value === null || value === undefined || value === "") return "--";
  const num = Number(value);
  if (!Number.isFinite(num)) return "--";
  return num.toFixed(3);
};

export const formatRate = (value: string | number | null | undefined): string => {
  if (value === null || value === undefined || value === "") return "--";
  const num = Number(value);
  if (!Number.isFinite(num)) return "--";
  return `${(num * 100).toFixed(2)}%`;
};

export const formatMonthDate = (d: Date): string => {
  const year = d.getFullYear();
  const month = `${d.getMonth() + 1}`.padStart(2, "0");
  return `${year}-${month}-01`;
};

export const monthFromIso = (iso: string): Date => {
  const base = new Date(iso);
  if (Number.isNaN(base.getTime())) return new Date();
  return new Date(base.getFullYear(), base.getMonth(), 1);
};
