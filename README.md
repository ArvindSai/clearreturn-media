# clearreturn-media

Images and the posting queue for @clearreturn.ca.

- `posts/<slug>/1.jpg …` + `caption.txt`: one folder per post (made by make_posts.py)
- `queue.json`: which post goes out on which date (Toronto time)
- `posted.json`: filled in automatically after each post
- A GitHub Action posts the next due item once a day at about 12:17 pm Toronto.
  Actions → "Publish next Instagram post" → "Run workflow" posts right away.
