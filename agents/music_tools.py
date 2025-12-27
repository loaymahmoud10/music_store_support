import sys, os
from sqlalchemy import text

# Add project root to Python path so db_utils can be imported
sys.path.append(os.path.dirname(os.path.dirname(__file__)))

from db_utils import get_engine_for_chinook_db

# Create a single shared engine for queries
engine = get_engine_for_chinook_db()

def get_albums_by_artist(artist_name: str):
    """
    Fetch albums for a given artist with partial, case-insensitive match.
    Example:
      Input: "Rolling Stones"
      Matches: "The Rolling Stones"
    """
    with engine.connect() as conn:
        result = conn.execute(
            text("""
                SELECT Title
                FROM Album
                JOIN Artist ON Album.ArtistId = Artist.ArtistId
                WHERE LOWER(Artist.Name) LIKE LOWER(:artist_name)
            """),
            {"artist_name": f"%{artist_name}%"}  # <-- Partial match here
        ).fetchall()

        return [row[0] for row in result]


def get_tracks_by_artist(artist_name: str):
    """Return a list of tracks by a given artist."""
    query = text("""
        SELECT Track.Name
        FROM Track
        JOIN Album ON Track.AlbumId = Album.AlbumId
        JOIN Artist ON Album.ArtistId = Artist.ArtistId
        WHERE Artist.Name LIKE :artist_name
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"artist_name": f"%{artist_name}%"}).fetchall()
    return [row[0] for row in rows]

def get_songs_by_genre(genre_name: str):
    """Return a list of songs that belong to a given genre."""
    query = text("""
        SELECT Track.Name
        FROM Track
        JOIN Genre ON Track.GenreId = Genre.GenreId
        WHERE Genre.Name LIKE :genre_name
    """)
    with engine.connect() as conn:
        rows = conn.execute(query, {"genre_name": f"%{genre_name}%"}).fetchall()
    return [row[0] for row in rows]

def check_for_songs(song_name: str):
    """Check if a song exists in the database (returns True/False)."""
    query = text("""
        SELECT COUNT(*) 
        FROM Track
        WHERE Name LIKE :song_name
    """)
    with engine.connect() as conn:
        count = conn.execute(query, {"song_name": f"%{song_name}%"}).scalar()
    return count > 0

def find_songs_by_name(song_name: str, artist: str = None):
    """
    Finds songs by name, optionally filtered by artist.
    Returns a list of dictionaries with TrackName, AlbumTitle, and ArtistName.
    """
    query = """
        SELECT t.Name AS TrackName, al.Title AS AlbumTitle, ar.Name AS ArtistName
        FROM Track t
        JOIN Album al ON t.AlbumId = al.AlbumId
        JOIN Artist ar ON al.ArtistId = ar.ArtistId
        WHERE t.Name = :song_name
    """

    params = {"song_name": song_name}

    # If an artist is provided, add it to the query
    if artist:
        query += " AND ar.Name = :artist"
        params["artist"] = artist

    with engine.connect() as conn:
        result = conn.execute(text(query), params).fetchall()
        return [
            {
                "TrackName": row.TrackName,
                "AlbumTitle": row.AlbumTitle,
                "ArtistName": row.ArtistName
            }
            for row in result
        ]



# Quick standalone test
if __name__ == "__main__":
    print("Albums by AC/DC:", get_albums_by_artist("AC/DC"))
    print("Tracks by AC/DC:", get_tracks_by_artist("AC/DC")[:5])
    print("Songs in Rock genre:", get_songs_by_genre("Rock")[:5])
    print("Check for song 'Smoke on the Water':", check_for_songs("Smoke on the Water"))
    print("Find songs named 'One':", find_songs_by_name("One"))
