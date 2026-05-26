# X API Dev Index

Last updated: 2026-03-28

Coverage: current public X API docs at `docs.x.com/x-api`, plus public X SDK/docs pages where they exposed route details for feature areas not fully enumerated in the main nav.

## Feature Index

### Fundamentals

- OAuth 2.0 Bearer Token and user-context auth
- fields and expansions for partial response shaping
- pagination across collection endpoints
- search query operators
- rate limits and usage tracking
- data dictionaries for posts, users, media, lists, spaces, DMs, and notes

### Content

- Post lookup
- recent search
- full-archive search
- counts
- timelines
- mentions
- sampled stream
- filtered stream
- Powerstream
- post analytics
- post edit history support

### Engagement

- create/delete posts
- likes
- reposts
- quote-post lookup
- hide replies
- bookmarks
- bookmark folders

### Identity and relationships

- user lookup
- user search
- follows
- followers
- mutes
- blocks
- affiliate data on user objects

### Messaging and collections

- direct messages
- lists
- pinned lists

### Discovery

- spaces
- communities
- trends
- news

### Media and eventing

- media upload
- metadata
- subtitles
- activity stream
- webhooks

### Governance and operations

- usage endpoint
- stream connections
- compliance jobs
- compliance streams
- likes streams
- Community Notes APIs

## Route Index

### Posts

#### Search and counts

- `GET /2/tweets/search/recent`
- `GET /2/tweets/search/all`
- `GET /2/tweets/counts/recent`
- `GET /2/tweets/counts/all`

#### Lookup and timelines

- `GET /2/tweets/:id`
- `GET /2/tweets`
- `GET /2/users/:id/tweets`
- `GET /2/users/:id/mentions`
- `GET /2/users/:id/timelines/reverse_chronological`
- `GET /2/users/by/username/:username/tweets`
- `GET /2/users/by/username/:username/mentions`

#### Write and moderation

- `POST /2/tweets`
- `DELETE /2/tweets/:id`
- `PUT /2/tweets/:tweet_id/hidden`

#### Reposts, quotes, likes

- `GET /2/tweets/:id/retweeted_by`
- `GET /2/tweets/:id/retweets`
- `GET /2/tweets/:id/quote_tweets`
- `GET /2/users/reposts_of_me`
- `POST /2/users/:id/retweets`
- `DELETE /2/users/:id/retweets/:tweet_id`
- `GET /2/tweets/:id/liking_users`
- `GET /2/users/:id/liked_tweets`
- `POST /2/users/:id/likes`
- `DELETE /2/users/:id/likes/:tweet_id`

#### Streams

- `GET /2/tweets/sample10/stream`
- `GET /2/tweets/search/stream`
- `GET /2/tweets/search/stream/rules`
- `POST /2/tweets/search/stream/rules`

#### Analytics

- `GET /2/tweets/analytics`

### Powerstream

- `GET /2/powerstream`
- `GET /2/powerstream/rules`
- `POST /2/powerstream/rules`
- `DELETE /2/powerstream/rules`

### Users

#### Lookup and search

- `GET /2/users`
- `GET /2/users/:id`
- `GET /2/users/by`
- `GET /2/users/by/username/:username`
- `GET /2/users/me`
- `GET /2/users/search`

#### Follows

- `GET /2/users/:id/following`
- `GET /2/users/:id/followers`
- `POST /2/users/:id/following`
- `DELETE /2/users/:source_user_id/following/:target_user_id`

#### Mutes

- `GET /2/users/:id/muting`
- `POST /2/users/:id/muting`
- `DELETE /2/users/:source_user_id/muting/:target_user_id`

#### Blocks

- `GET /2/users/:id/blocking`

### Direct Messages

#### Lookup

- `GET /2/dm_events`
- `GET /2/dm_events/:id`
- `GET /2/dm_conversations/:dm_conversation_id/dm_events`
- `GET /2/dm_conversations/with/:participant_id/dm_events`

#### Write and delete

- `POST /2/dm_conversations`
- `POST /2/dm_conversations/:dm_conversation_id/messages`
- `POST /2/dm_conversations/with/:participant_id/messages`
- `DELETE /2/dm_events/:id`

#### DM controls

- `POST /2/users/:id/dm/block`
- `POST /2/users/:id/dm/unblock`

### Lists

#### Lookup

- `GET /2/lists/:id`
- `GET /2/users/:id/owned_lists`
- `GET /2/lists/:id/tweets`

#### Membership

- `GET /2/lists/:id/members`
- `GET /2/users/:id/list_memberships`
- `POST /2/lists/:id/members`
- `DELETE /2/lists/:id/members/:user_id`

#### Management

- `POST /2/lists`
- `PUT /2/lists/:id`
- `DELETE /2/lists/:id`

#### Follows and pins

- `POST /2/users/:id/followed_lists`
- `DELETE /2/users/:id/followed_lists/:list_id`
- `GET /2/users/:id/pinned_lists`
- `POST /2/users/:id/pinned_lists`
- `DELETE /2/users/:id/pinned_lists/:list_id`

### Bookmarks

- `GET /2/users/:id/bookmarks`
- `GET /2/users/:id/bookmarks/folders`
- `GET /2/users/:id/bookmarks/folders/:folder_id`
- `POST /2/users/:id/bookmarks`
- `DELETE /2/users/:id/bookmarks/:tweet_id`

### Spaces

- `GET /2/spaces/:id`
- `GET /2/spaces`
- `GET /2/spaces/:id/tweets`
- `GET /2/spaces/by/creator_ids`
- `GET /2/spaces/search`
- `GET /2/spaces/:id/buyers`
- `GET /2/users/:id/following/spaces`

### Communities

- `GET /2/communities/:id`
- `GET /2/communities/search`

### Community Notes

- `GET /2/notes/search/posts_eligible_for_notes`
- `GET /2/notes/search/notes_written`
- `POST /2/notes`
- `POST /2/evaluate_note`

### Trends

- `GET /2/users/personalized_trends`
- `GET /2/trends/by/woeid/:id`

### News

- `GET /2/news/:id`
- `GET /2/news/search`

### Media

#### Upload

- `POST /2/media/upload`
- `GET /2/media/upload`
- `POST /2/media/upload/initialize`
- `POST /2/media/upload/:id/append`
- `POST /2/media/upload/:id/finalize`

#### Metadata and subtitles

- `POST /2/media/metadata`
- `POST /2/media/subtitles`
- `DELETE /2/media/subtitles`

### Activity Stream

- `GET /2/activity/stream`
- `GET /2/activity/subscriptions`
- `POST /2/activity/subscriptions`
- `PUT /2/activity/subscriptions/:subscription_id`
- `DELETE /2/activity/subscriptions/:subscription_id`

### Webhooks

- `GET /2/webhooks`
- `POST /2/webhooks`
- `PUT /2/webhooks/:webhook_id`
- `DELETE /2/webhooks/:webhook_id`
- `POST /2/webhooks/replay`

### Usage

- `GET /2/usage/tweets`

### Stream Connections

- `GET /2/connections`
- `DELETE /2/connections/all`
- `DELETE /2/connections/{endpoint_id}`
- `DELETE /2/connections`

### Compliance

#### Batch jobs

- `GET /2/compliance/jobs`
- `GET /2/compliance/jobs/:job_id`
- `POST /2/compliance/jobs`

#### Streams

- `GET /2/compliance/firehose/stream`
- `GET /2/compliance/sample10/stream`
- `GET /2/likes/compliance/stream`

### Likes Streams

- `GET /2/likes/firehose/stream`
- `GET /2/likes/sample10/stream`

## Dev Notes

### Auth split

- app auth is standard for lookup, search, counts, many streams, usage, and connection management
- user auth is required for posting, likes, reposts, follows, mutes, bookmarks, DMs, list writes, and similar user actions

### Data-shaping features

- `tweet.fields`
- `user.fields`
- `media.fields`
- `place.fields`
- `poll.fields`
- `list.fields`
- `space.fields`
- `dm_event.fields`
- `note.fields`
- `expansions`

### Useful search and streaming features

- recent search for operational queries and live monitoring
- full-archive search for historical backfill
- counts endpoints for trend curves without hydrating full post payloads
- filtered stream for rule-driven monitoring
- Powerstream for lower-latency stream delivery
- sampled streams when broad coverage matters more than exact targeting

### Notes

- affiliates are represented as user-object data, not a standalone route family in the current public docs
- post edit history is exposed through post data and lookup behavior, not a dedicated top-level route family
- search operators, fields, and expansions are core features used across route families rather than their own endpoints

## Primary Sources

- https://docs.x.com/x-api/introduction
- https://docs.x.com/x-api/fundamentals/rate-limits
- https://docs.x.com/x-api/posts/filtered-stream/introduction
- https://docs.x.com/x-api/connections/introduction
- https://docs.x.com/x-api/media/introduction
- https://docs.x.com/x-api/direct-messages/lookup/quickstart
- https://docs.x.com/xdks/python/reference/xdk.community_notes
