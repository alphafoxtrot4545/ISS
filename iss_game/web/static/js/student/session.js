// The player's login token and calls to the game server.
import {postJson, toast} from "../common.js";

const KEY = "issrace_token";
export const session = {token: localStorage.getItem(KEY), onReset: () => {}};

export function saveToken(token) {
  session.token = token;
  if (token) localStorage.setItem(KEY, token); else localStorage.removeItem(KEY);
}

export async function post(url, obj) {
  try {
    const j = await postJson(url, obj);
    if (j.reset) session.onReset(j.error);
    return j;
  } catch (e) { return {error: "Can't reach the game server. Check your internet connection."}; }
}

export async function act(msg, quiet) {
  const r = await post("/api/action", Object.assign({token: session.token}, msg));
  if (r.error && !quiet) toast(r.error, true);
  return r;
}
