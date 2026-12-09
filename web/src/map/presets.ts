/** Copied from contracts/design/maplibre-presets.json for Vite. */
export default {
  "metroLine": {
    "line-color": "#2A3350",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.504,
      13,
      1.2,
      16,
      2.52
    ],
    "line-opacity": 0.45
  },
  "metroStop": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.84,
      13,
      2,
      16,
      4.2
    ],
    "circle-color": [
      "match",
      [
        "at",
        0,
        [
          "get",
          "routes"
        ]
      ],
      "A",
      "#3DDC97",
      "B",
      "#E6E04A",
      "C",
      "#FF7A59",
      "#6E6654"
    ],
    "circle-opacity": 0.45
  },
  "stringWire": {
    "line-color": "#5A4520",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.6,
      13,
      1,
      16,
      1.6
    ]
  },
  "fillerBulb": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.546,
      13,
      1.3,
      16,
      2.73
    ],
    "circle-color": "#FFB03A",
    "circle-opacity": 0.8
  },
  "stopHalo": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      3.78,
      13,
      9,
      16,
      18.9
    ],
    "circle-blur": 1,
    "circle-color": "#FFB03A",
    "circle-opacity": [
      "interpolate",
      [
        "linear"
      ],
      [
        "zoom"
      ],
      10,
      0.275,
      13,
      0.55
    ]
  },
  "stopBulb": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      1.218,
      13,
      2.9,
      16,
      6.09
    ],
    "circle-color": "#FFC95E"
  },
  "tramHalo": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      6.5,
      13,
      6.5,
      16,
      13.65
    ],
    "circle-blur": 1,
    "circle-color": "#FFF6DC",
    "circle-opacity": [
      "interpolate",
      [
        "linear"
      ],
      [
        "zoom"
      ],
      10,
      0.475,
      13,
      0.95
    ]
  },
  "tram": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      [
        "match",
        [
          "get",
          "k"
        ],
        0,
        3,
        1,
        3,
        3
      ],
      13,
      [
        "match",
        [
          "get",
          "k"
        ],
        0,
        3,
        1,
        3,
        3
      ],
      16,
      [
        "match",
        [
          "get",
          "k"
        ],
        0,
        3.99,
        1,
        3,
        3
      ]
    ],
    "circle-color": "#FFFFFF",
    "circle-opacity": [
      "match",
      [
        "get",
        "k"
      ],
      0,
      1,
      1,
      0.55,
      0.28
    ]
  },
  "vehicleStanding": {
    "circle-radius": [
      "interpolate",
      [
        "linear"
      ],
      [
        "zoom"
      ],
      10,
      1.2,
      13,
      1.8,
      16,
      4
    ],
    "circle-color": "#FFE8B0",
    "circle-stroke-color": "#6E6654",
    "circle-stroke-width": 1
  },
  "vehicleNoSignal": {
    "circle-radius": [
      "interpolate",
      [
        "linear"
      ],
      [
        "zoom"
      ],
      11,
      1.6,
      15,
      4
    ],
    "circle-color": "#07090F",
    "circle-stroke-color": "#7A8499",
    "circle-stroke-width": 1
  },
  "vehicleFocus": {
    "circle-radius": 4,
    "circle-color": "#FFE8B0"
  },
  "tramFlag": {
    "circle-radius": 3,
    "circle-color": "#2A2F3A",
    "circle-stroke-color": "#8FD3FF",
    "circle-stroke-width": 1.5
  },
  "jamGlow": {
    "line-color": "#FF2740",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      11.2,
      13,
      16,
      16,
      33.6
    ],
    "line-blur": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      11.2,
      13,
      16,
      16,
      33.6
    ],
    "line-opacity": 0.62
  },
  "jamWire": {
    "line-color": "#4A0F1A",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.98,
      13,
      1.4,
      16,
      2.24
    ]
  },
  "jamHalo": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      [
        "case",
        [
          "==",
          [
            "get",
            "stop"
          ],
          1
        ],
        7.56,
        5.6
      ],
      13,
      [
        "case",
        [
          "==",
          [
            "get",
            "stop"
          ],
          1
        ],
        10.8,
        8
      ],
      16,
      [
        "case",
        [
          "==",
          [
            "get",
            "stop"
          ],
          1
        ],
        22.68,
        16.8
      ]
    ],
    "circle-blur": 1,
    "circle-color": "#FF2740",
    "circle-opacity": 0.75
  },
  "jamBulb": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      [
        "case",
        [
          "==",
          [
            "get",
            "stop"
          ],
          1
        ],
        2.639,
        1.68
      ],
      13,
      [
        "case",
        [
          "==",
          [
            "get",
            "stop"
          ],
          1
        ],
        3.77,
        2.4
      ],
      16,
      [
        "case",
        [
          "==",
          [
            "get",
            "stop"
          ],
          1
        ],
        7.917,
        5.04
      ]
    ],
    "circle-color": [
      "case",
      [
        "==",
        [
          "get",
          "out"
        ],
        1
      ],
      "#4A0F1A",
      "#FF2740"
    ]
  },
  "vehicleStalledHalo": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      10.5,
      13,
      15,
      16,
      31.5
    ],
    "circle-blur": 1,
    "circle-color": "#FF2740",
    "circle-opacity": 0.95
  },
  "vehicleStalled": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      2.38,
      13,
      3.4,
      16,
      7.14
    ],
    "circle-color": "#FFD0D6",
    "circle-stroke-color": "#FF2740",
    "circle-stroke-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      1.08,
      13,
      1.8,
      16,
      2.88
    ]
  },
  "snowdrift": {
    "line-color": "#8FD3FF",
    "line-width": [
      "match",
      [
        "get",
        "plus_min"
      ],
      [
        0,
        10
      ],
      8,
      20,
      6,
      4
    ],
    "line-blur": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.84,
      13,
      2,
      16,
      4.2
    ],
    "line-opacity": 0.95
  },
  "queue": {
    "line-color": "#8FD3FF",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      4.2,
      13,
      6,
      16,
      12.6
    ],
    "line-blur": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      0.84,
      13,
      2,
      16,
      4.2
    ],
    "line-opacity": 0.95
  },
  "cableSeveredUnder": {
    "line-color": "#030408",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      4.2,
      13,
      6,
      16,
      12.6
    ]
  },
  "cableSevered": {
    "line-color": "#FF2740",
    "line-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      2.1,
      13,
      3,
      16,
      6.3
    ],
    "line-dasharray": [
      1.6,
      1.4
    ]
  },
  "deadBulb": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      3.045,
      13,
      4.35,
      16,
      9.135
    ],
    "circle-color": "#030408",
    "circle-stroke-color": "#FF2740",
    "circle-stroke-width": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      1.26,
      13,
      1.8,
      16,
      2.88
    ]
  },
  "selectRing": {
    "circle-radius": [
      "interpolate",
      [
        "exponential",
        1.6
      ],
      [
        "zoom"
      ],
      10,
      10.4,
      13,
      13,
      16,
      19.5
    ],
    "circle-opacity": 0,
    "circle-stroke-color": "#FFF4DC",
    "circle-stroke-width": 2
  },
  "lantern": {
    "circle-radius": 7,
    "circle-color": "#6E6654"
  },
  "stopMinZoom": [
    "step",
    [
      "get",
      "rank"
    ],
    12.6,
    3,
    12.1,
    4,
    11.5,
    5,
    0
  ],
  "glowCapFar": 0.5,
  "tramTailPx": 4.5,
  "tapStopPx": 20,
  "tapCablePx": 10,
  "dimOpacity": 0.25,
  "_note": "DECK ONLY (Meet, 360p): not built in the app; the deck copies these values. Applies to pitchJamTramHaloDim and pitchOverrides.",
  "pitchJamTramHaloDim": 0.3,
  "pitchOverrides": {
    "metroLine": {
      "line-opacity": 0
    },
    "metroStop": {
      "circle-opacity": 0
    },
    "stringWire": {
      "line-color": "#2A3350",
      "line-width": 9,
      "line-opacity": 0.45
    },
    "fillerBulb": {
      "circle-opacity": 0
    },
    "stopHalo": {
      "circle-radius": 64,
      "circle-opacity": 0.8
    },
    "stopBulb": {
      "circle-radius": 11
    },
    "tramHalo": {
      "circle-radius": 36,
      "circle-color": "#FFB03A",
      "circle-opacity": 0.6
    },
    "tram": {
      "circle-radius": 5,
      "circle-color": "#FFE8B0",
      "circle-opacity": 1
    },
    "vehicleStanding": {
      "circle-radius": 6,
      "circle-stroke-width": 3
    },
    "vehicleNoSignal": {
      "circle-radius": 6,
      "circle-stroke-width": 3
    },
    "vehicleFocus": {
      "circle-radius": 6
    },
    "tramFlag": {
      "circle-radius": 9,
      "circle-stroke-width": 3
    },
    "jamGlow": {
      "line-opacity": 0
    },
    "jamWire": {
      "line-opacity": 0
    },
    "jamHalo": {
      "circle-opacity": 0
    },
    "jamBulb": {
      "circle-opacity": 0
    },
    "vehicleStalledHalo": {
      "circle-radius": 36,
      "circle-color": "#FFB03A",
      "circle-opacity": 0.8
    },
    "vehicleStalled": {
      "circle-radius": 6,
      "circle-color": "#FFE8B0",
      "circle-stroke-width": 0
    },
    "snowdrift": {
      "line-width": [
        "match",
        [
          "get",
          "plus_min"
        ],
        [
          0,
          10
        ],
        18,
        20,
        14,
        10
      ],
      "line-blur": 0,
      "line-opacity": 1
    },
    "queue": {
      "line-width": 14,
      "line-blur": 0,
      "line-opacity": 1
    },
    "cableSeveredUnder": {
      "line-opacity": 0
    },
    "cableSevered": {
      "line-width": 9
    },
    "deadBulbHalo": {
      "circle-radius": 128,
      "circle-blur": 1,
      "circle-color": "#FF2740",
      "circle-opacity": 0.8
    },
    "deadBulb": {
      "circle-radius": 15,
      "circle-color": "#2A2F3A",
      "circle-stroke-width": 9
    },
    "selectRing": {
      "circle-radius": 45,
      "circle-stroke-width": 9
    },
    "lantern": {
      "circle-opacity": 0
    }
  }
} as const;
