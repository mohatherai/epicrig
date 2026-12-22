let state = {
    busy: false,
    slow: false,
    lastChoice: null,
    toast: null,
    estimate: { status: "idle" },
    catalog: { status: "idle" },
    settings: { status: "idle" },
    art: {},
    needs: {},
};
const listeners = new Set();
let toastId = 0;
export const getState = () => state;
export function setState(patch) {
    state = { ...state, ...patch };
    listeners.forEach((listener) => listener(state));
}
/** Draw now, then again whenever the selected slice is replaced by a new object. */
export function watch(select, render) {
    let last = select(state);
    render(last);
    listeners.add((next) => {
        const slice = select(next);
        if (slice !== last) {
            last = slice;
            render(slice);
        }
    });
}
/** Show a short message in the corner. */
export function notify(tone, message) {
    toastId += 1;
    setState({ toast: { id: toastId, tone, message } });
}
