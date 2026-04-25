from collections import defaultdict
import base64
import os
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from django.db.models import Avg
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework import status
from analytics_engine.scoring import calculate_focus_score, build_feature_vector
from interventions.services import InterventionController
from ml_engine.services import MLPredictor
from .models import ActivityLog, FocusScoreLog, DistractionApp, BrowserBlockConfig
from .serializers import ActivityLogSerializer, FocusScoreLogSerializer, DistractionAppSerializer

_spotify_token_cache = {"token": None, "expires_at": 0}
_default_blocked_keywords = ["game", "games", "gaming", "valorant", "minecraft"]


def get_browser_block_config():
    cfg = BrowserBlockConfig.objects.first()
    if cfg:
        return cfg
    return BrowserBlockConfig.objects.create(blocked_keywords=_default_blocked_keywords)


def classify_distraction(payload):
    app_name = (payload.get("active_app") or "").lower()
    keywords = [k.lower() for k in (payload.get("extracted_keywords") or [])]
    configured_apps = list(
        DistractionApp.objects.filter(is_active=True).values_list("name", flat=True)
    )

    matched_apps = [name for name in configured_apps if name.lower() in app_name]
    matched_keywords = [k for k in keywords if k in {"game", "games", "food", "youtube", "reels", "instagram"}]
    is_distracted = bool(matched_apps or matched_keywords)
    return {
        "is_distracted": is_distracted,
        "matched_apps": matched_apps,
        "matched_keywords": matched_keywords,
    }


def classify_browser_content(payload):
    url = (payload.get("url") or "").lower()
    title = (payload.get("title") or "").lower()
    text = (payload.get("text") or "").lower()
    combined = f"{url} {title} {text}"

    configured_apps = list(
        DistractionApp.objects.filter(is_active=True).values_list("name", flat=True)
    )
    matched_apps = [name for name in configured_apps if name.lower() in combined]

    payload_keywords = payload.get("blocked_keywords")
    if payload_keywords is None:
        configured_keywords = get_browser_block_config().blocked_keywords or _default_blocked_keywords
    else:
        configured_keywords = payload_keywords
    blocked_keywords = set(k.strip().lower() for k in configured_keywords if str(k).strip())
    matched_keywords = [k for k in blocked_keywords if k in combined]

    is_youtube = "youtube.com" in url or "youtu.be" in url
    should_block = bool(matched_apps or matched_keywords)
    if matched_apps:
        reason = "configured_app_match"
    elif matched_keywords:
        reason = "keyword_match"
    else:
        reason = None
    return {
        "should_block": should_block,
        "is_youtube": is_youtube,
        "reason": reason,
        "matched_apps": matched_apps,
        "matched_keywords": matched_keywords,
    }

class ActivityAPIView(APIView):
    predictor=MLPredictor()
    def get(self, request):
        return Response(ActivityLogSerializer(ActivityLog.objects.all()[:50],many=True).data)
    def post(self, request):
        payload=request.data.copy()
        fv=build_feature_vector(payload)
        pred=self.predictor.predict(fv)
        signal = classify_distraction(payload)

        focus_probability = float(pred["focus_probability"])
        distraction_probability = float(pred["distraction_probability"])
        if signal["is_distracted"]:
            # boost distraction confidence when explicit distraction apps/keywords are found
            distraction_probability = min(1.0, distraction_probability + 0.25)
            focus_probability = max(0.0, 1.0 - distraction_probability)

        payload["focus_probability"] = focus_probability
        payload["distraction_probability"] = distraction_probability
        metadata = payload.get("metadata") or {}
        metadata["classification"] = signal
        payload["metadata"] = metadata
        s=ActivityLogSerializer(data=payload); s.is_valid(raise_exception=True); log=s.save()
        raw, smooth = calculate_focus_score(log.distraction_probability)
        FocusScoreLog.objects.create(score=raw, smoothed_score=smooth)
        intervention=InterventionController().evaluate(
            smoothed_score=smooth,
            latest_activity=log,
            explicit_distraction=signal["is_distracted"],
            matched_apps=signal["matched_apps"],
            matched_keywords=signal["matched_keywords"],
        )
        return Response({"activity": ActivityLogSerializer(log).data, "focus_score": {"raw": raw, "smoothed": smooth}, "intervention": intervention}, status=201)

class FocusScoreAPIView(APIView):
    def get(self, request):
        latest=FocusScoreLog.objects.first()
        if not latest:
            return Response({"score":0, "smoothed_score":0})
        return Response(FocusScoreLogSerializer(latest).data)

class InterventionAPIView(APIView):
    controller=InterventionController()
    def get(self, request):
        return Response(self.controller.get_recent_logs(limit=30))
    def post(self, request):
        reason=request.data.get("reason","manual_trigger")
        return Response(self.controller.log_manual_intervention(reason=reason), status=201)

class DashboardDataAPIView(APIView):
    def get(self, request):
        activities=ActivityLog.objects.all()[:120]
        scores=FocusScoreLog.objects.all()[:120]
        app_usage=defaultdict(int)
        for a in activities:
            app_usage[a.active_app]+=1
        avg=ActivityLog.objects.aggregate(avg=Avg("distraction_probability"))["avg"] or 0
        return Response({
            "timestamp": timezone.now().isoformat(),
            "focus_scores": FocusScoreLogSerializer(scores,many=True).data,
            "recent_activity": ActivityLogSerializer(activities[:25],many=True).data,
            "app_usage": app_usage,
            "avg_distraction_probability": round(float(avg),4),
            "interventions": InterventionController().get_recent_logs(limit=25),
            "distraction_apps": DistractionAppSerializer(DistractionApp.objects.filter(is_active=True), many=True).data,
        })


class LabelRecentActivityAPIView(APIView):
    """
    Store ground-truth labels directly into ActivityLog.metadata.
    This avoids schema changes while enabling real dataset creation.

    POST payload:
      - label: 0 or 1 (0=focused, 1=distracted)
      - minutes: optional int, default 2 (label last N minutes of activity rows)
      - note: optional string (e.g., "coding", "youtube")
    """

    def post(self, request):
        label = request.data.get("label")
        minutes = request.data.get("minutes", 2)
        rows = request.data.get("rows")
        note = (request.data.get("note") or "").strip()[:140]

        if label not in (0, 1, "0", "1", True, False):
            return Response({"detail": "label must be 0 or 1"}, status=status.HTTP_400_BAD_REQUEST)
        normalized_label = 1 if str(label).lower() in {"1", "true"} else 0
        try:
            minutes = int(minutes)
        except (TypeError, ValueError):
            minutes = 2
        minutes = max(1, min(30, minutes))

        qs = ActivityLog.objects.all()
        if rows is not None:
            try:
                rows = int(rows)
            except (TypeError, ValueError):
                rows = 0
            rows = max(1, min(500, rows))
            qs = qs[:rows]
        else:
            since = timezone.now() - timezone.timedelta(minutes=minutes)
            qs = qs.filter(timestamp__gte=since)
        updated = 0
        labeled_at = timezone.now().isoformat()
        for row in qs:
            meta = row.metadata or {}
            meta["ground_truth"] = normalized_label
            meta["ground_truth_at"] = labeled_at
            if note:
                meta["ground_truth_note"] = note
            row.metadata = meta
            row.save(update_fields=["metadata"])
            updated += 1

        return Response(
            {"updated_rows": updated, "label": normalized_label, "minutes": minutes},
            status=status.HTTP_200_OK,
        )

class DistractionAppsAPIView(APIView):
    def get(self, request):
        apps = DistractionApp.objects.all()
        return Response(DistractionAppSerializer(apps, many=True).data)

    def post(self, request):
        serializer = DistractionAppSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(serializer.data, status=201)


class DistractionAppDetailAPIView(APIView):
    def delete(self, request, app_id):
        deleted, _ = DistractionApp.objects.filter(id=app_id).delete()
        if deleted == 0:
            return Response({"detail": "Not found"}, status=404)
        return Response(status=204)


class BrowserDistractionCheckAPIView(APIView):
    def post(self, request):
        signal = classify_browser_content(request.data or {})
        response = {
            "should_block": signal["should_block"],
            "reason": signal["reason"],
            "matched_apps": signal["matched_apps"],
            "matched_keywords": signal["matched_keywords"],
            "message": "This page is blocked by Focus Guardian. Back to study mode.",
        }
        return Response(response)


class BrowserBlockConfigAPIView(APIView):
    def get(self, request):
        cfg = get_browser_block_config()
        return Response({"blocked_keywords": cfg.blocked_keywords or _default_blocked_keywords})

    def post(self, request):
        keywords = request.data.get("blocked_keywords")
        if not isinstance(keywords, list):
            return Response({"detail": "blocked_keywords must be a list"}, status=400)
        cleaned = []
        seen = set()
        for item in keywords:
            word = str(item).strip().lower()
            if not word or word in seen:
                continue
            cleaned.append(word)
            seen.add(word)
        cfg = get_browser_block_config()
        cfg.blocked_keywords = cleaned or _default_blocked_keywords
        cfg.save(update_fields=["blocked_keywords", "updated_at"])
        return Response({"blocked_keywords": cfg.blocked_keywords})


def _get_spotify_token():
    client_id = os.environ.get("SPOTIFY_CLIENT_ID")
    client_secret = os.environ.get("SPOTIFY_CLIENT_SECRET")
    if not client_id or not client_secret:
        return None, "Spotify credentials are missing"

    now = int(time.time())
    if _spotify_token_cache["token"] and _spotify_token_cache["expires_at"] > now + 30:
        return _spotify_token_cache["token"], None

    auth = base64.b64encode(f"{client_id}:{client_secret}".encode("utf-8")).decode("utf-8")
    token_req = Request(
        "https://accounts.spotify.com/api/token",
        data=b"grant_type=client_credentials",
        headers={
            "Authorization": f"Basic {auth}",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    try:
        with urlopen(token_req, timeout=10) as resp:
            token_payload = resp.read().decode("utf-8")
    except HTTPError as exc:
        return None, f"Spotify auth failed: {exc.code}"
    except Exception:
        return None, "Spotify auth request failed"

    import json

    parsed = json.loads(token_payload)
    token = parsed.get("access_token")
    expires_in = int(parsed.get("expires_in", 3600))
    if not token:
        return None, "Spotify auth response missing token"

    _spotify_token_cache["token"] = token
    _spotify_token_cache["expires_at"] = now + expires_in
    return token, None


def _itunes_search_tracks(query, limit):
    params = urlencode({"term": query, "media": "music", "entity": "song", "limit": limit})
    req = Request(f"https://itunes.apple.com/search?{params}", method="GET")
    with urlopen(req, timeout=10) as resp:
        payload = resp.read().decode("utf-8")

    import json

    parsed = json.loads(payload)
    tracks = []
    for item in parsed.get("results", []):
        preview_url = item.get("previewUrl")
        # iTunes previews are generally playable; keep only entries with audio preview.
        if not preview_url:
            continue
        tracks.append(
            {
                "id": str(item.get("trackId") or item.get("collectionId") or item.get("artistId")),
                "name": item.get("trackName") or item.get("collectionName") or "Untitled",
                "artists": item.get("artistName") or "Unknown artist",
                "album": item.get("collectionName") or "",
                "preview_url": preview_url,
                "spotify_url": item.get("trackViewUrl") or item.get("collectionViewUrl"),
                "image_url": item.get("artworkUrl100") or item.get("artworkUrl60"),
                "source": "itunes",
            }
        )
    return tracks


class SpotifyTrackSearchAPIView(APIView):
    def get(self, request):
        query = (request.query_params.get("q") or "lofi study").strip()
        try:
            limit = min(max(int(request.query_params.get("limit", 12)), 1), 25)
        except (TypeError, ValueError):
            limit = 12
        token, error = _get_spotify_token()
        tracks = []
        source = "spotify"
        warning = None

        if not error:
            params = urlencode({"q": query, "type": "track", "limit": limit, "market": "IN"})
            search_req = Request(
                f"https://api.spotify.com/v1/search?{params}",
                headers={"Authorization": f"Bearer {token}"},
                method="GET",
            )
            try:
                with urlopen(search_req, timeout=10) as resp:
                    payload = resp.read().decode("utf-8")
                import json
                data = json.loads(payload)
                for item in data.get("tracks", {}).get("items", []):
                    album_images = item.get("album", {}).get("images", [])
                    artists = ", ".join([a.get("name", "") for a in item.get("artists", []) if a.get("name")])
                    preview_url = item.get("preview_url")
                    if not preview_url:
                        continue
                    tracks.append(
                        {
                            "id": item.get("id"),
                            "name": item.get("name"),
                            "artists": artists,
                            "album": item.get("album", {}).get("name"),
                            "preview_url": preview_url,
                            "spotify_url": item.get("external_urls", {}).get("spotify"),
                            "image_url": album_images[1].get("url") if len(album_images) > 1 else (album_images[0].get("url") if album_images else None),
                            "source": "spotify",
                        }
                    )
            except HTTPError as exc:
                warning = f"Spotify search failed: {exc.code}"
            except Exception:
                warning = "Spotify search request failed"
        else:
            warning = error

        if not tracks:
            source = "itunes"
            try:
                tracks = _itunes_search_tracks(query, limit)
            except Exception:
                return Response(
                    {"query": query, "tracks": [], "error": "Both Spotify and iTunes lookup failed."},
                    status=502,
                )

        return Response({"query": query, "tracks": tracks, "source": source, "warning": warning})
