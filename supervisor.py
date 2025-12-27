# supervisor.py
import re
import logging
from typing import Dict, List, Optional, TypedDict
from sqlalchemy import text


# Local imports
from verification import verify_customer
from db_utils import engine,update_favorite_genre, get_favorite_genre
from agents.music_tools import (
    get_albums_by_artist,
    get_tracks_by_artist,
    get_songs_by_genre,
    check_for_songs,
    find_songs_by_name,
)
from agents.invoice_tools import (
    get_invoices_by_customer_sorted_by_date,
    get_invoices_sorted_by_unit_price,
)

# ------------------------------------
# Final Respone
# ------------------------------------

def build_final_message(response: dict) -> str:
    """
    Builds a natural language response for the user,
    including HITL handling for verification and other cases.
    """
    # Check if there are results
    if "results" not in response or not response["results"]:
        return "I couldn't find any useful information for your request."

    parts = []

    # --- Check for HITL_REQUIRED in any sub-agent ---
    for key, result in response["results"].items():
        if isinstance(result, dict) and result.get("status") == "HITL_REQUIRED":
            return result.get("message", "Additional information is required to proceed.")

    # --- Verification Success ---
    verify_data = response["results"].get("verify")
    if verify_data and verify_data.get("status") == "SUCCESS":
        parts.append(f"Customer verification successful for customer ID {verify_data['customer_id']}.")

    # --- Invoice Data ---
    invoice_data = response["results"].get("invoice")
    if invoice_data and "data" in invoice_data and invoice_data["data"]:
        latest = invoice_data["data"][0]
        date = latest['InvoiceDate'].split(" ")[0]  # keep only YYYY-MM-DD
        parts.append(f"- Your most recent purchase was on {date} for a total amount of ${latest['Total']}.")

    # --- Music Albums ---
    music_data = response["results"].get("music")
    if music_data and music_data.get("op") == "albums_by_artist" and music_data.get("data"):
        albums = music_data["data"]
        album_lines = "\n".join([f"{i+1}. {album}" for i, album in enumerate(albums)])
        parts.append("Available Rolling Stones albums:\n" + album_lines)

    # --- Music Tracks (preferences) ---
    if music_data and music_data.get("op") == "tracks_by_artist" and music_data.get("data"):
        tracks = music_data["data"]
        track_lines = "\n".join([f"{i+1}. {track}" for i, track in enumerate(tracks)])
        parts.append("Here are some tracks based on your preferences:\n" + track_lines)

    # --- If no parts were generated ---
    if not parts:
        return "I couldn't find any useful information for your request."

    return "I've found the information you requested:\n\n" + "\n\n".join(parts) + \
           "\n\nIf you need any more details about these albums or have any other questions, feel free to ask!"







# ------------------------------------
# Logging Configuration
# ------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%H:%M:%S"
)

logger = logging.getLogger(__name__)

# ------------------------------------
# State Definition
# ------------------------------------
class State(TypedDict):
    messages: List[Dict[str, str]]
    customer_id: Optional[int]
    preferences: Optional[Dict[str, str]]


# ------------------------------------
# Intent Detection
# ------------------------------------

def detect_intent(q: str):
    """
    Detects multiple intents within a single query.
    Returns a list of detected intents in order of appearance.
    """
    q_lower = q.lower()

    intents = []

    # 1. Verification by email or phone
    if re.search(r'\bverify\b|\bemail\b|\bphone\b|\bmy phone number is\b', q_lower):
        intents.append("verify")

    # 2. Invoice-related
    if "invoice" in q_lower or "purchase" in q_lower or "recent order" in q_lower:
        intents.append("invoice")

    # **3. Preference-related (NEW)**
    if q_lower.startswith("i like") or "favorite genre" in q_lower:
        intents.append("preference")

    # 4. Music-related
    if "album" in q_lower or "song" in q_lower or "track" in q_lower:
        intents.append("music")

    # Default
    if not intents:
        intents.append("unknown")

    return intents




# ------------------------------------
# Music Parser
# ------------------------------------
def parse_music(q: str) -> Dict[str, str]:
    q_lower = q.lower()

    # --- Albums by artist ---
    m = re.search(r"albums?(?:\s+\w+)*\s+by\s+(?:the\s+)?([a-zA-Z\s]+)", q, re.I)
    if m:
        return {"op": "albums_by_artist", "artist": m.group(1).strip()}

    # --- Tracks or songs by artist ---
    m = re.search(r"(tracks?|songs?)\s+by\s+(.*)$", q, re.I)
    if m:
        return {"op": "tracks_by_artist", "artist": m.group(2).strip()}

    # --- Songs by genre ---
    m = re.search(r"(songs?|tracks?)\s+in\s+(.*)\s+genre", q, re.I)
    if m:
        return {"op": "songs_by_genre", "genre": m.group(2).strip()}

    # --- Songs that match preferences or favorites ---
    if "songs" in q_lower and ("preferences" in q_lower or "favorite" in q_lower or "recommend" in q_lower):
        return {"op": "songs_by_preferences"}

    # --- Check song with optional artist ---
    m = re.search(
        r"^(?:check|do you have|have you got)\s+(?:song\s+)?(.+?)(?:\s+by\s+(.+))?$",
        q.strip(),
        re.I
    )
    if m:
        song_name = m.group(1).strip()
        artist_name = m.group(2).strip() if m.group(2) else None
        logger.debug(f"Regex matched song: {song_name} | Artist: {artist_name}")
        return {"op": "check_song", "name": song_name, "artist": artist_name}

    # --- Default ---
    return {"op": "unknown"}






# ------------------------------------
# Verification Handler
# ------------------------------------
def handle_verify(q: str, state: dict) -> dict:
    """
    Verifies a customer using either email or phone.
    """
    q_lower = q.lower()

    # Extract email if present
    import re
    email_match = re.search(r'[\w\.-]+@[\w\.-]+', q_lower)
    phone_match = re.search(r'\+\d{2}\s?\(\d{2}\)\s?\d{4}-\d{4}', q_lower)

    if not email_match and not phone_match:
        return {"type": "verify", "status": "ERROR", "message": "No valid email or phone provided."}

    with engine.connect() as conn:
        if email_match:
            email = email_match.group(0)
            result = conn.execute(
                text("SELECT CustomerId FROM Customer WHERE Email = :email"),
                {"email": email}
            ).fetchone()
        else:
            phone = phone_match.group(0)
            result = conn.execute(
                text("SELECT CustomerId FROM Customer WHERE Phone = :phone"),
                {"phone": phone}
            ).fetchone()

    if result:
        customer_id = result[0]
        return {
            "type": "verify",
            "status": "SUCCESS",
            "customer_id": customer_id,
            "preferences": {}
        }

    return {
        "type": "verify",
        "status": "NOT_FOUND",
        "message": "Customer not found with provided details."
    }


# ------------------------------------
# Preference Handler
# ------------------------------------
def handle_preference(q: str, state: State) -> Dict:
    if not state.get("customer_id"):
        return {
            "type": "preference",
            "status": "HITL_REQUIRED",
            "message": "Please verify your account by providing your customer ID or email first."
        }

    try:
        q_lower = q.lower().strip()

        # Case 1: User sets favorite genre
        if q_lower.startswith("i like"):
            genre = q.split("like", 1)[1].strip()
            if not genre:
                return {
                    "type": "preference",
                    "updated": False,
                    "reason": "No genre specified."
                }

            update_favorite_genre(state["customer_id"], genre)
            state["preferences"]["favorite_genre"] = genre
            logger.info(f"Updated favorite genre to {genre} for customer {state['customer_id']}")

            return {
                "type": "preference",
                "updated": True,
                "customer_id": state["customer_id"],
                "favorite_genre": genre
            }

        # Case 2: Retrieve favorite genre
        elif "favorite genre" in q_lower:
            genre = get_favorite_genre(state["customer_id"])
            return {
                "type": "preference",
                "updated": False,
                "customer_id": state["customer_id"],
                "favorite_genre": genre if genre else "Not set"
            }

        return {
            "type": "preference",
            "updated": False,
            "reason": "Could not understand preference request."
        }

    except Exception as e:
        logger.error(f"Preference handling error: {e}")
        return {"type": "preference", "status": "ERROR", "message": str(e)}


# ------------------------------------
# Music Handler
# ------------------------------------
def handle_music(q: str, state: State) -> Dict:
    if not state.get("customer_id"):
        return {
            "type": "music",
            "status": "HITL_REQUIRED",
            "message": "Customer not verified. Please verify first."
        }

    try:
        p = parse_music(q)

        # 1. Albums by artist
        if p["op"] == "albums_by_artist":
            artist = p["artist"]
            state["preferences"]["favorite_artist"] = artist
            
            albums = get_albums_by_artist(artist)
            # Check if no albums were found
            if not albums:
             return {
            "type": "music",
            "status": "NO_RESULTS",
            "message": f"No albums found for artist '{artist}'. Please try a different artist."
            }
            
            return {
                "type": "music",
                "op": "albums_by_artist",
                "data": albums
            }

        # 2. Tracks by artist
        if p["op"] == "tracks_by_artist":
            artist = p["artist"]
            return {
                "type": "music",
                "op": "tracks_by_artist",
                "data": get_tracks_by_artist(artist)
            }

        # 3. Songs by genre
        if p["op"] == "songs_by_genre":
            genre = p["genre"]
            return {
                "type": "music",
                "op": "songs_by_genre",
                "data": get_songs_by_genre(genre)
            }

        # 4. Songs by preferences (NEW LOGIC)
        if p["op"] == "songs_by_preferences":
            favorite_artist = state.get("preferences", {}).get("favorite_artist")
            if not favorite_artist:
                return {
                    "type": "music",
                    "status": "HITL_REQUIRED",
                    "message": "Favorite artist not set. Please tell me what artist you like."
                }

            
            return {
                "type": "music",
                "op": "tracks_by_artist",
                "data": get_tracks_by_artist(favorite_artist)
            }

        # 5. Check song with optional artist
        if p["op"] == "check_song":
            matches = find_songs_by_name(p["name"], artist=p.get("artist"))
            if not matches:
                return {
                    "type": "music",
                    "op": "check_song",
                    "status": "NOT_FOUND",
                    "message": "No songs found with that name."
                }

            if len(matches) == 1:
                return {
                    "type": "music",
                    "op": "check_song",
                    "status": "SUCCESS",
                    "data": matches
                }

            return {
                "type": "music",
                "op": "check_song",
                "status": "HITL_REQUIRED",
                "message": f"Multiple songs found with the name '{p['name']}'. Please choose one by specifying the artist.",
                "options": matches
            }

        # 6. Default fallback
        return {"type": "music", "op": "unknown", "data": None}

    except Exception as e:
        logger.error(f"Music handling error: {e}")
        return {"type": "music", "status": "ERROR", "message": str(e)}





# ------------------------------------
# Invoice Handler
# ------------------------------------
def handle_invoice(q: str, state: State) -> Dict:
    if not state.get("customer_id"):
        return {
            "type": "invoice",
            "status": "HITL_REQUIRED",
            "message": "Customer not verified. Please verify first."
        }
        
    try:
        if not state.get("customer_id"):
            return {
                "type": "invoice",
                "status": "HITL_REQUIRED",
                "message": "Customer not verified. Please verify first."
            }

        if "top" in q.lower() or "highest total" in q.lower():
            return {
                "type": "invoice",
                "op": "top",
                "data": get_invoices_sorted_by_unit_price()
            }

        return {
            "type": "invoice",
            "op": "by_customer",
            "data": get_invoices_by_customer_sorted_by_date(state["customer_id"]),
        }

    except Exception as e:
        logger.error(f"Invoice handling error: {e}")
        return {"type": "invoice", "status": "ERROR", "message": str(e)}


# ------------------------------------
# Main Router
# ------------------------------------
def supervisor_respond(q: str, state: dict) -> dict:
    detected_intents = detect_intent(q)
    combined_response = {
        "type": "combined",
        "message": "",
        "results": {}
    }

    for intent in detected_intents:
        if intent == "verify":
            verify_result = handle_verify(q, state)
            combined_response["results"]["verify"] = verify_result

            # Update state if verification succeeded
            if verify_result.get("status") == "SUCCESS":
                state["customer_id"] = verify_result.get("customer_id")

        elif intent == "preference":
            preference_result = handle_preference(q, state)
            combined_response["results"]["preference"] = preference_result

        elif intent == "invoice":
            invoice_result = handle_invoice(q, state)
            combined_response["results"]["invoice"] = invoice_result

        elif intent == "music":
            music_result = handle_music(q, state)
            combined_response["results"]["music"] = music_result

        else:
            combined_response["results"]["unknown"] = {"data": None}

    # ✅ Build the final user-friendly message before returning
    combined_response["message"] = build_final_message(combined_response)

    return combined_response




# ------------------------------------
# Human-in-the-Loop Simulation
# ------------------------------------
def simulate_human_response(system_response: Dict) -> Optional[str]:
    if system_response.get("status") != "HITL_REQUIRED":
        return None

    print("\n--- HUMAN ACTION REQUIRED ---")
    print(system_response["message"])

    if system_response["type"] == "music" and "options" in system_response:
        print("\nAvailable matches:")
        for idx, option in enumerate(system_response["options"], start=1):
            print(f"{idx}. {option['TrackName']} by {option['ArtistName']} (Album: {option['AlbumTitle']})")
        return input("Enter refined query (e.g., check song One by Metallica): ")

    return input("Enter corrected verification query (e.g., verify email luisg@embraer.com.br): ")


# ------------------------------------
# Interactive CLI
# ------------------------------------
if __name__ == "__main__":
    state: State = {"messages": [], "customer_id": None, "preferences": {}}
    print("Supervisor is running. Type 'exit' to quit.\n")

    while True:
        try:
            query = input("Q: ").strip()
            if query.lower() == "exit":
                print("Exiting supervisor.")
                break

            # Run supervisor and get structured response
            response = supervisor_respond(query, state)

            # ✅ Print only the human-readable message
            print("A:", response["message"])

            # Optional: Store conversation in state
            state["messages"].append({
                "query": query,
                "response": response["message"]
            })

            # Handle HITL
            while response.get("status") == "HITL_REQUIRED":
                correction = simulate_human_response(response)
                if not correction:
                    break
                response = supervisor_respond(correction, state)
                print("\n[AFTER HUMAN INPUT]")
                print("Q:", correction)
                print("A:", response["message"])

        except KeyboardInterrupt:
            print("\nExiting supervisor.")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {e}")

            
