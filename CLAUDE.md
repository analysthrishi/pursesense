# PurseSense: Measures live YouTube fan consensus from comments to reveal which IPL 2027 auction targets justify their price tag.

## Who it's for
IPL franchise analysts and team stakeholders monitoring supporter reaction during the IPL 2027 mini-auction (December 16, 2026).

## The one problem it solves
Live YouTube auction chatter moves too fast and mixes star-power hype with genuine tactical approval, making it impossible for teams to quickly see whether fans view a signing as a smart bargain or an overpay.

## Version 1 features (only 3)
1. A user can view an auction-day consensus dashboard showing which players are buzzing, "Worth It" buys, bargains, or overhyped based on live YouTube comment metrics.
2. A user can filter all views by franchise (All + 10 IPL teams), comment tone (Positive, Neutral, Negative), and dashboard lens (Buzz vs. Value scatter plot and Top 5 most-liked/replied comments).
3. A user can track a timeline of fan sentiment shifts across key auction moments throughout the day.

## Not in version 1
- User accounts, logins, or saved watchlists
- Data sources outside YouTube (no X/Twitter, Reddit, or Instagram scraping)
- Embedded YouTube video players or automated AI trade recommendations

## Every screen, in order
- Home (Live Auction Command Center): Top KPI summary cards, global filter bar (Team, Tone, Lens), Buzz vs. Value scatter plot, Sentiment Timeline chart, and Top 5 Evidence Comments panel.
- Squad & Purse Tracker: Table of all 10 franchises showing retained players, auction buys, status (Sold/Unsold/Upcoming), and remaining purse.

## Data Models & DynamoDB Schema
- Franchise (team_code, name, total_purse, remaining_purse, slots_left)
- Player (player_id, name, role, team_code, status, base_price, sold_price, buzz_score, value_approval_pct, mention_count)
- Comment (comment_id, player_id, team_code, text, tone, value_tag, like_count, reply_count, timestamp)
- SentimentSnapshot (timestamp, auction_milestone, positive_pct, neutral_pct, negative_pct, comment_volume)

## Scoring & Chart Logic
- **Buzz Index (X-Axis, 0–100):**
  - `Raw_Buzz = Direct_Mentions + (0.2 * Total_Likes) + (0.5 * Total_Replies)`
  - `Buzz_Score = (Player_Raw_Buzz / Max_Player_Raw_Buzz_In_Batch) * 100`
- **Value Sentiment % (Y-Axis, 0–100%):**
  - Excludes neutral comments. Based on comment tone, with no minimum number of comments.
  - `Value_Approval_Pct = (Positive_Comments / (Positive_Comments + Negative_Comments)) * 100`
  - A comment posted again on the same video with the same text (20+ characters) counts once.
- **Scatter Plot Quadrants:**
  - Vertical midline at `Buzz = 50`, horizontal midline at `Value = 50%`.
  - Top-Right: Consensus Star / Worth It | Bottom-Right: Overhyped | Top-Left: Hidden Gem / Bargain | Bottom-Left: Low Priority.

## Tech Stack & AWS Constraints
- **Frontend:** Next.js (App Router, TypeScript, Tailwind CSS, Recharts) hosted on AWS Amplify.
- **Backend & Ingestion:** Python 3.12 on AWS Lambda, scheduled via Amazon EventBridge every 3 minutes.
- **API & Storage:** Amazon API Gateway (HTTP API) + Amazon DynamoDB.
- **Infrastructure:** AWS SAM (`template.yaml`).
- **Security:** Public dashboard (no login). Read `YOUTUBE_API_KEY` from AWS Secrets Manager / environment variables—never hardcode keys.

## Look and feel
- **Vibe:** Bold, premium, analytical (Bloomberg Terminal meets ESPNcricinfo Auction Tracker)
- **Colors:** Background `#0B0B0C`, Text `#F5F5F4`, Accent `#D4AF37` (Gold), Subtle Border `#27272A`
- **Fonts:** Playfair Display for headings, Inter for body and numbers
- **Shape:** Sharp corners (`2px` radius), flat cards with `1px` borders, no drop shadows
- **Mode and device:** Dark mode, desktop-first
