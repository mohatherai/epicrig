// Steam games page (games.html): the requirements check for the laptop in the address.
import { mountLibrary } from "./components/library.js";
import { mountPage } from "./components/page.js";
import { linkedMachine } from "./share.js";

mountPage();
mountLibrary(linkedMachine());
