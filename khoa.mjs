// Mã hóa stdin bằng mật khẩu trong biến môi trường MAT_KHAU, ghi ra tệp nêu ở tham số.
// PBKDF2-SHA256 600.000 vòng, AES-256-GCM. Muối cố định theo kho để điện thoại nhớ được khóa; IV mới mỗi lần.
import { readFileSync, writeFileSync } from "node:fs";
import { webcrypto as w } from "node:crypto";
const mk = process.env.MAT_KHAU || "";
if ([...mk].length < 12) { console.error("DỪNG: mật khẩu (secret MAT_KHAU) phải dài từ 12 ký tự"); process.exit(1); }
const ro = readFileSync(0);
try { if (!JSON.parse(ro).ds.length) throw 0; } catch { console.error("DỪNG: không có kết quả để mã hóa"); process.exit(1); }
const muoi = Buffer.from(readFileSync(new URL("trang/muoi.txt", import.meta.url), "utf8").trim(), "hex");
const goc = await w.subtle.importKey("raw", new TextEncoder().encode(mk.normalize("NFC")), "PBKDF2", false, ["deriveKey"]);
const khoa = await w.subtle.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: muoi, iterations: 600000 }, goc, { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
const iv = w.getRandomValues(new Uint8Array(12));
const ma = Buffer.from(await w.subtle.encrypt({ name: "AES-GCM", iv }, khoa, ro));
writeFileSync(process.argv[2], JSON.stringify({ iv: Buffer.from(iv).toString("base64"), du_lieu: ma.toString("base64") }));
console.error("Đã mã hóa");
