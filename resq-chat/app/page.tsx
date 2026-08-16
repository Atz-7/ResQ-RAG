"use client";

import dynamic from "next/dynamic";
import { FormEvent, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { supabase } from "../lib/supabase";

const LocationMap = dynamic(
  () => import("./LocationMap"),
  {
    ssr: false,
    loading: () => (
      <div className="map-loading">
        Loading emergency map...
      </div>
    ),
  }
);

interface Message {
  role: "assistant" | "user";
  content: string;
}

interface Location {
  lat: number;
  lng: number;
}

export default function Home() {

  const router = useRouter();

  /* --------------------------------
     USER
  -------------------------------- */

  const [userEmail, setUserEmail] = useState<string | null>(null);

  /* --------------------------------
     CHAT
  -------------------------------- */

  const [messages, setMessages] = useState<Message[]>([
    {
      role: "assistant",
      content:
        "Hi! I'm ResQ-RAG 🛟\nTell me what is happening and I'll help you identify the safest response using the available emergency SOPs.",
    },
  ]);

  const [input, setInput] = useState("");

  const [loading, setLoading] = useState(false);

  /* --------------------------------
     LOCATION
  -------------------------------- */

  const [location, setLocation] = useState<Location>({
    lat: 22.5726,
    lng: 88.3639,
  });

  /* --------------------------------
     SESSION
  -------------------------------- */

  useEffect(() => {

    const getUser = async () => {

      const {
        data: { session },
      } = await supabase.auth.getSession();

      if (!session) {
        router.replace("/auth");
        return;
      }

      setUserEmail(session.user.email ?? null);
    };

    getUser();

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange(
      (_event, session) => {

        if (!session) {
          router.replace("/auth");
          return;
        }

        setUserEmail(session.user.email ?? null);
      }
    );

    return () => {
      subscription.unsubscribe();
    };

  }, [router]);

  /* --------------------------------
     SEND MESSAGE
  -------------------------------- */

  const sendMessage = async (
    e?: FormEvent
  ) => {

    e?.preventDefault();

    const query = input.trim();

    if (!query || loading) {
      return;
    }

    const userMessage: Message = {
      role: "user",
      content: query,
    };

    setMessages((previous) => [
      ...previous,
      userMessage,
    ]);

    setInput("");
    setLoading(true);

    try {

      const response = await fetch(
        "http://127.0.0.1:8000/api/emergency",
        {
          method: "POST",

          headers: {
            "Content-Type": "application/json",
          },

          body: JSON.stringify({
            query,
            lat: location.lat,
            lng: location.lng,
          }),
        }
      );

      if (!response.ok) {
        throw new Error(
          `Backend returned ${response.status}`
        );
      }

      const data = await response.json();

      const assistantMessage: Message = {
        role: "assistant",
        content:
          data.plan ||
          "I couldn't generate a response.",
      };

      setMessages((previous) => [
        ...previous,
        assistantMessage,
      ]);

    } catch (error) {

      console.error(error);

      setMessages((previous) => [
        ...previous,
        {
          role: "assistant",
          content:
            "⚠️ I couldn't connect to the ResQ-RAG emergency server. Please make sure the FastAPI backend is running on port 8000.",
        },
      ]);

    } finally {

      setLoading(false);

    }
  };

  /* --------------------------------
     SIGN OUT
  -------------------------------- */

  const signOut = async () => {

    await supabase.auth.signOut();

    router.replace("/auth");
    router.refresh();
  };

  /* --------------------------------
     RENDER
  -------------------------------- */

  return (

    <main className="resq-app">

      {/* HEADER */}

      <header className="resq-header">

        <div className="brand">

          <div className="brand-logo">
            🛟
          </div>

          <div>
            <h1>ResQ-RAG</h1>

            <p>
              Emergency Intelligence
            </p>
          </div>

        </div>


        <div className="header-right">

          <div className="online-status">
            <span />
            Online
          </div>

          {userEmail && (
            <div className="user-area">

              <div className="user-avatar">
                {userEmail.charAt(0).toUpperCase()}
              </div>

              <span>
                {userEmail}
              </span>

              <button
                onClick={signOut}
                className="logout-button"
              >
                Sign out
              </button>

            </div>
          )}

        </div>

      </header>


      {/* MAIN */}

      <div className="resq-content">


        {/* LEFT SIDE */}

        <section className="chat-section">

          <div className="chat-title">

            <div>

              <h2>
                Emergency Assistant
              </h2>

              <p>
                Describe the situation and ResQ will search the relevant emergency SOPs.
              </p>

            </div>

            <div className="shield">
              🛡️
            </div>

          </div>


          {/* MESSAGES */}

          <div className="messages">

            {messages.map(
              (message, index) => (

                <div
                  key={index}
                  className={
                    message.role === "user"
                      ? "message-row user-row"
                      : "message-row assistant-row"
                  }
                >

                  {message.role === "assistant" && (
                    <div className="bot-avatar">
                      🛟
                    </div>
                  )}

                  <div
                    className={
                      message.role === "user"
                        ? "message user-message"
                        : "message assistant-message"
                    }
                  >

                    <div className="message-label">

                      {message.role === "user"
                        ? "You"
                        : "ResQ-RAG"}

                    </div>

                    <div className="message-content">

                      {message.content
                        .split("\n")
                        .map(
                          (line, i) => (
                            <span key={i}>
                              {line}
                              <br />
                            </span>
                          )
                        )}

                    </div>

                  </div>

                </div>

              )
            )}


            {loading && (

              <div className="message-row assistant-row">

                <div className="bot-avatar">
                  🛟
                </div>

                <div className="message assistant-message">

                  <div className="message-label">
                    ResQ-RAG
                  </div>

                  <div className="typing">

                    <span />
                    <span />
                    <span />

                    <em>
                      Searching emergency SOPs...
                    </em>

                  </div>

                </div>

              </div>

            )}

          </div>


          {/* INPUT */}

          <form
            className="chat-input-area"
            onSubmit={sendMessage}
          >

            <textarea
              value={input}
              onChange={(e) =>
                setInput(e.target.value)
              }
              onKeyDown={(e) => {

                if (
                  e.key === "Enter" &&
                  !e.shiftKey
                ) {

                  e.preventDefault();

                  sendMessage();
                }

              }}
              placeholder="Describe the emergency situation..."
              rows={2}
            />

            <button
              type="submit"
              disabled={
                loading ||
                !input.trim()
              }
              className="send-button"
            >
              {loading ? "..." : "SEND"}
            </button>

          </form>

        </section>


        {/* RIGHT SIDE */}

        <aside className="location-section">

          <div className="location-header">

            <div>

              <h2>
                📍 Emergency Location
              </h2>

              <p>
                Click anywhere on the map to select the incident location.
              </p>

            </div>

          </div>


          <LocationMap
            location={location}
            onLocationSelect={setLocation}
          />


          <div className="coordinates">

            <div>
              <span>
                LATITUDE
              </span>

              <strong>
                {location.lat.toFixed(6)}
              </strong>
            </div>

            <div>
              <span>
                LONGITUDE
              </span>

              <strong>
                {location.lng.toFixed(6)}
              </strong>
            </div>

          </div>


          <div className="location-info">

            <span className="location-dot">
              ●
            </span>

            <div>

              <strong>
                Location selected
              </strong>

              <p>
                ResQ-RAG will search SOPs around this location.
              </p>

            </div>

          </div>


          <div className="safety-note">

            <strong>
              🛟 Life-safety first
            </strong>

            <p>
              In a real emergency, contact appropriate local emergency services. ResQ-RAG is an AI decision-support tool and does not dispatch responders automatically.
            </p>

          </div>

        </aside>

      </div>

    </main>
  );
}