// Lets the API layer tell the app that the session ended (without importing React code).
let handler = null;
export const setUnauthorizedHandler = (fn) => { handler = fn; };
export const notifyUnauthorized = () => handler?.();
