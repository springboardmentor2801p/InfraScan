export function getPermissions() {
  try { return new Set(JSON.parse(localStorage.getItem("infrascan_permissions") || "[]")); }
  catch { return new Set(); }
}

export function hasPermission(permission) {
  return getPermissions().has(permission);
}
