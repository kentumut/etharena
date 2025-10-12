import React, { useState, useEffect } from 'react';

export default function MathLoader() {
  const [rotation, setRotation] = useState(0);
  const [equationIndex, setEquationIndex] = useState(0);

  const equations = [
    'O(log n)',
    'P = NP ?',
    'f(n) = f(n-1) + f(n-2)',
    'while(true) { ... }',
    '2^n - 1'
  ];

  useEffect(() => {
    const rotationInterval = setInterval(() => {
      setRotation(prev => (prev + 2) % 360);
    }, 20);

    const equationInterval = setInterval(() => {
      setEquationIndex(prev => (prev + 1) % equations.length);
    }, 2000);

    return () => {
      clearInterval(rotationInterval);
      clearInterval(equationInterval);
    };
  }, []);

  return (
    <div className="relative w-48 h-48">
      {/* Outer rotating ring */}
      <div
        className="absolute inset-0 w-48 h-48"
        style={{ transform: `rotate(${rotation}deg)` }}
      >
        <div className="absolute top-0 left-1/2 w-3 h-3 bg-red-600 rounded-full -translate-x-1/2 shadow-lg shadow-red-600/50" />
        <div className="absolute bottom-0 left-1/2 w-3 h-3 bg-red-500 rounded-full -translate-x-1/2 shadow-lg shadow-red-500/50" />
        <div className="absolute left-0 top-1/2 w-3 h-3 bg-red-700 rounded-full -translate-y-1/2 shadow-lg shadow-red-700/50" />
        <div className="absolute right-0 top-1/2 w-3 h-3 bg-red-400 rounded-full -translate-y-1/2 shadow-lg shadow-red-400/50" />
      </div>

      {/* Middle rotating polygon */}
      <div
        className="absolute inset-0 w-48 h-48 flex items-center justify-center"
        style={{ transform: `rotate(${-rotation * 1.5}deg)` }}
      >
        <div className="w-32 h-32 border-2 border-red-600/40"
             style={{ clipPath: 'polygon(50% 0%, 100% 38%, 82% 100%, 18% 100%, 0% 38%)' }}>
        </div>
      </div>

      {/* Center content */}
      <div className="relative w-48 h-48 flex flex-col items-center justify-center">
        <div className="text-center">
          <div className="text-3xl mb-4 animate-pulse">
            <span className="text-red-600">π</span>
            <span className="text-red-500 mx-1">∞</span>
            <span className="text-red-700">∑</span>
          </div>

          <div className="h-8 mb-4 flex items-center justify-center">
            <div
              key={equationIndex}
              className="text-red-600 font-mono text-sm animate-fadeIn"
            >
              {equations[equationIndex]}
            </div>
          </div>

          <div className="text-red-600/70 text-xs tracking-wider">
            CALCULATING
            <span className="inline-block w-12 text-left">
              <span className="animate-dots">...</span>
            </span>
          </div>
        </div>
      </div>

      {/* Orbiting particles */}
      {[0, 120, 240].map((offset, i) => (
        <div
          key={i}
          className="absolute inset-0 w-48 h-48"
          style={{ transform: `rotate(${rotation * 2 + offset}deg)` }}
        >
          <div
            className={`absolute top-4 left-1/2 w-2 h-2 rounded-full -translate-x-1/2 ${
              i === 0 ? 'bg-red-500/60' : i === 1 ? 'bg-red-600/60' : 'bg-red-700/60'
            }`}
          />
        </div>
      ))}

      <style jsx>{`
        @keyframes fadeIn {
          from {
            opacity: 0;
            transform: translateY(-10px);
          }
          to {
            opacity: 1;
            transform: translateY(0);
          }
        }

        @keyframes dots {
          0%, 20% {
            content: '';
          }
          40% {
            content: '.';
          }
          60% {
            content: '..';
          }
          80%, 100% {
            content: '...';
          }
        }

        .animate-fadeIn {
          animation: fadeIn 0.5s ease-out;
        }

        .animate-dots::after {
          content: '...';
          animation: dots 1.5s infinite;
        }
      `}</style>
    </div>
  );
}
