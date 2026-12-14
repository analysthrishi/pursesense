import { compact, dayClock } from "@/lib/format";
import type { Comment } from "@/lib/types";

const TONE = { Positive: "bg-positive", Neutral: "bg-neutral", Negative: "bg-negative" } as const;
const TAG = { WORTH_IT: "Worth It", OVERHYPED: "Overhyped", NONE: "" } as const;

export default function CommentCard({ comment }: { comment: Comment }) {
  const link = `https://www.youtube.com/watch?v=${encodeURIComponent(comment.video_id)}&lc=${encodeURIComponent(comment.comment_id)}`;
  return (
    <li className="border-t border-line py-3 first:border-t-0 first:pt-0">
      <p className="line-clamp-4 whitespace-pre-line break-words text-sm">{comment.text}</p>
      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
        <span className="flex items-center gap-1">
          <span aria-hidden className={`size-2 ${TONE[comment.tone]}`} />
          {comment.tone}
        </span>
        {TAG[comment.value_tag] && <span className="text-gold">{TAG[comment.value_tag]}</span>}
        <span>{compact(comment.like_count)} likes</span>
        <span>{compact(comment.reply_count)} replies</span>
        <span>{dayClock(comment.timestamp)}</span>
        <a href={link} target="_blank" rel="noopener noreferrer" className="underline hover:text-ink">
          View on YouTube
        </a>
      </div>
      {comment.players.length > 0 && (
        <p className="mt-1 text-xs text-muted">{comment.players.slice(0, 4).join(", ")}</p>
      )}
    </li>
  );
}
