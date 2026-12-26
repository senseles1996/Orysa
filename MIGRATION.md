# Mixin Refactoring

## Summary

The monolithic `SocialHandler` class (~31,000 lines, ~535 methods) has been split into domain mixins.

## Before

```python
class SocialHandler(BaseHTTPRequestHandler):
    # 535 methods, 31k lines
```

## After

```python
class SocialHandler(
    AuthMixin, FeedMixin, AvatarMixin, MessagesMixin,
    ModerationMixin, LiveMixin, SettingsMixin, GroupsMixin,
    NotificationsMixin, SearchMixin, PeopleMixin,
    MissionsMixin, HelpBetaMixin, HelpersMixin,
    MiscMixin, ApiMixin, PagesMixin,
    BaseHTTPRequestHandler
):
    # ~70 infrastructure methods remain
```

## Mixin breakdown

| Mixin | Purpose |
|-------|---------|
| auth | Login, register, password recovery |
| feed | Feed, watch, posts, likes |
| avatar | 3D avatar, model studio |
| messages | Direct messages |
| moderation | Reports, appeals, blocks |
| live | Live rooms, gifts |
| settings | User settings, profile |
| groups | Groups, city, channels |
| notifications | Notification list |
| search | Search, tags, trending |
| people | People directory, follows |
| missions | Missions, collections |
| help_beta | Help, beta, install |
| helpers | Private helpers, infrastructure |
| api | API endpoints |
| pages | Remaining pages |
| misc | Uncategorized actions |

## Verification

```bash
python3 scripts/verify_mixins.py
```

## Notes

- Method resolution follows Python MRO (left to right)
- Avoid duplicate method names across mixins
- Some f-strings require Python 3.12+
- Routes are registered in `routes.py` Router


## Remaining work

- Redistribute remaining ~88 methods from `misc.py` to domain mixins
- Move more pattern-based routes into the Router
- Consider Composition for new modules (live gifts, avatar wardrobe)
- Add integration tests for mixin method resolution
- Profile and optimize hot paths (feed, avatar render)

## Verification

```bash
python3 scripts/verify_mixins.py   # no name conflicts
python3 scripts/architecture.py    # overview
```
