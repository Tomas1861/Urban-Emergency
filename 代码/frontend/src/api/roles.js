import http from "./client";

export const listRoles = (params = {}) => http.get("/api/roles", {params});
export const createRole = (payload) => http.post("/api/roles", payload);
