import createClient from "openapi-fetch";
import type { paths } from "./schema";

const client = createClient<paths>({
  baseUrl: import.meta.env.PUBLIC_API_BASE_URL,
});

export default client;
