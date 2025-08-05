import React from 'react';

function DosAndDonts() {
  const earthquakeData = [
    {
      phase: "Before an Earthquake",
      dos: [
        "Follow and advocate local safe building codes for earthquake-resistant construction.",
        "Follow and advocate upgrading poorly built structures.",
        "Make a plan and be ready for an emergency.",
        "Identify medical centers, fire stations, and organize rescue mock drills.",
        "Know the electric and water shut-off locations in your house.",
        "Keep heavy objects, glasses, and cutlery on lower shelves.",
        "Avoid placing flower pots on parapets."
      ],
      donts: [
        "Don’t ignore local building codes and construction standards.",
        "Don’t delay in making an emergency preparedness plan.",
        "Don’t block access to emergency exits or utility shut-offs.",
        "Don’t place fragile or heavy items on high shelves.",
        "Don’t leave unsecured items that could fall during shaking."
      ]
    },
    {
      phase: "During an Earthquake",
      dos: [
        "Keep calm and reassure others.",
        "If outdoors, move to an open space away from buildings and wires.",
        "If indoors, take cover under sturdy furniture or door frames.",
        "Stay away from glass windows, doors, and outside walls.",
        "If in a vehicle, stop safely and stay inside.",
        "Free all pets and domestic animals.",
        "Extinguish any open flames immediately."
      ],
      donts: [
        "Don’t panic or cause panic in others.",
        "Don’t rush out of the building—avoid stampedes.",
        "Don’t use elevators.",
        "Don’t use matches or candles (risk of gas leaks).",
        "Don’t stand near trees, poles, or buildings while outside."
      ]
    },
    {
      phase: "After an Earthquake",
      dos: [
        "Keep stock of clean water, food, and first-aid supplies.",
        "Help the injured and inform hospitals as needed.",
        "Listen to radio/TV for aftershock alerts and updates.",
        "Be prepared for aftershocks.",
        "Turn off gas valves and power if needed.",
        "Open doors and cupboards carefully—items may fall."
      ],
      donts: [
        "Don’t spread or believe rumors.",
        "Don’t use electrical switches if gas leak is suspected.",
        "Don’t reopen gas valves until verified safe.",
        "Don’t drink unverified water—risk of contamination.",
        "Don’t ignore injuries—seek help immediately."
      ]
    }
  ];

  return (
    <div className="space-y-12 p-6 max-w-6xl mx-auto">
      <h1 className="text-4xl font-bold text-gray-900 text-center">Do's and Don'ts of Earthquake Safety</h1>

      {earthquakeData.map((phase, idx) => (
        <div key={idx} className="space-y-6">
          <h2 className="text-2xl font-bold text-blue-800 border-b pb-2">{phase.phase}</h2>
          
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Do's Box */}
            <div className="bg-green-50 border border-green-200 p-6 rounded-lg shadow-sm">
              <h3 className="text-xl font-semibold text-green-700 mb-4">✅ Do's</h3>
              <ul className="space-y-3 list-disc list-inside text-green-900 text-md">
                {phase.dos.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>

            {/* Don'ts Box */}
            <div className="bg-red-50 border border-red-200 p-6 rounded-lg shadow-sm">
              <h3 className="text-xl font-semibold text-red-700 mb-4">❌ Don'ts</h3>
              <ul className="space-y-3 list-disc list-inside text-red-900 text-md">
                {phase.donts.map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default DosAndDonts;
