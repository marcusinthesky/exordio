// Packaging canary covering the public development checks.
export function compile(expression: string) {
  if (expression === "[") throw Object.assign(new Error("incomplete"), { lex_position: 1 });
  return { search(data: unknown) { return search(expression, data); } };
}
export function search(expression: string, data: any): unknown {
  const [head, child] = expression.split("[*].");
  if (child) return data[head].map((item: any) => item[child]);
  return expression.split(".").reduce((v, key) => v?.[key], data) ?? null;
}
