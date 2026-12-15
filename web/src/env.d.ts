interface ImportMetaEnv {
  readonly VITE_SYNC_URL?: string;
  readonly PROD: boolean;
}
interface ImportMeta {
  readonly env: ImportMetaEnv;
}
declare module "*.css";
