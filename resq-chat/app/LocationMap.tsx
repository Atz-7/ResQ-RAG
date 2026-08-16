"use client";

import { useEffect } from "react";
import {
  MapContainer,
  TileLayer,
  Marker,
  useMap,
  useMapEvents,
} from "react-leaflet";

import L from "leaflet";
import type { LeafletMouseEvent } from "leaflet";

import "leaflet/dist/leaflet.css";

interface Location {
  lat: number;
  lng: number;
}

interface LocationMapProps {
  location: Location;
  onLocationSelect: (location: Location) => void;
}

interface MapClickHandlerProps {
  onLocationSelect: (location: Location) => void;
}

interface MapCenterProps {
  location: Location;
}

/* -----------------------------------------
   FIX LEAFLET DEFAULT MARKER
----------------------------------------- */

const markerIcon = L.icon({
  iconUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",

  iconRetinaUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",

  shadowUrl:
    "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",

  iconSize: [25, 41],

  iconAnchor: [12, 41],

  popupAnchor: [1, -34],

  shadowSize: [41, 41],
});


/* -----------------------------------------
   HANDLE MAP CLICK
----------------------------------------- */

function MapClickHandler({
  onLocationSelect,
}: MapClickHandlerProps) {

  useMapEvents({

    click(event: LeafletMouseEvent) {

      onLocationSelect({
        lat: event.latlng.lat,
        lng: event.latlng.lng,
      });

    },

  });

  return null;
}


/* -----------------------------------------
   MOVE MAP WHEN LOCATION CHANGES
----------------------------------------- */

function MapCenter({
  location,
}: MapCenterProps) {

  const map = useMap();

  useEffect(() => {

    map.setView(
      [location.lat, location.lng],
      map.getZoom()
    );

  }, [location.lat, location.lng, map]);

  return null;
}


/* -----------------------------------------
   LOCATION MAP
----------------------------------------- */

export default function LocationMap({
  location,
  onLocationSelect,
}: LocationMapProps) {

  return (

    <div className="w-full h-[400px] rounded-xl overflow-hidden border border-slate-700">

      <MapContainer
        center={[location.lat, location.lng]}
        zoom={13}
        scrollWheelZoom={true}
        className="w-full h-full"
      >

        <TileLayer
          attribution="&copy; OpenStreetMap contributors"
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />

        <Marker
          position={[location.lat, location.lng]}
          icon={markerIcon}
        />

        <MapCenter
          location={location}
        />

        <MapClickHandler
          onLocationSelect={onLocationSelect}
        />

      </MapContainer>

    </div>

  );
}