
const youtubeHosts = new Set([
  "youtube.com",
  "www.youtube.com",
  "m.youtube.com",
  "youtu.be",
]);

const videoIdPattern = /^[A-Za-z0-9_-]{11}$/;

export function getYoutubeVideoId(value: string): string | undefined{
  try{
    const url = new URL(value);

    if(
      url.protocol !== "https:" ||
      !youtubeHosts.has(url.hostname) ||
      url.username ||
      url.password ||
      url.port
    ){
      return undefined;
    }

    let videoId: string | null | undefined;

    const segments = url.pathname.split("/").filter(Boolean);

    if (url.hostname === "youtu.be"){
      videoId = segments[0];
    } else if (url.pathname === "/watch"){
      videoId = url.searchParams.get("v");
    } else if (
      segments[0] === "shorts" ||
      segments[0] === "embed" ||
      segments[0] === "live"
    ){
      videoId = segments[1];
    }

    return videoId && videoIdPattern.test(videoId)
      ? videoId
      : undefined;
  } catch{
    return undefined;
  }
}
