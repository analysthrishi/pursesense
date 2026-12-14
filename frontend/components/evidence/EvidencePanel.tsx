import Panel from "@/components/ui/Panel";
import type { Comment } from "@/lib/types";
import CommentCard from "./CommentCard";

export default function EvidencePanel({ title, comments }: { title: string; comments: Comment[] }) {
  return (
    <Panel title={title} note="Top 5">
      {comments.length
        ? <ul>{comments.map((c) => <CommentCard key={c.comment_id} comment={c} />)}</ul>
        : <p className="py-8 text-center text-sm text-muted">No comments match these filters yet.</p>}
    </Panel>
  );
}
