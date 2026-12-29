import client from "./client";

export async function checkApiHealth(): Promise<boolean> {
  try {
    const { data, error } = await client.GET("/health/live");

    return !error && data?.status === "ok";
  } catch {
    return false;
  }
}
