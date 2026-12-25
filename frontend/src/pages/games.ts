import { mountLibrary } from "../components/library.js";
import { mountShell } from "../components/shell.js";
import { linkedMachine } from "../share.js";

mountShell();
mountLibrary(linkedMachine());
