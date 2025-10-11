import React from "react";
import ReactMarkdown from "react-markdown";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import "katex/dist/katex.min.css";

export const LatexRenderer = ({ question }) => {
  return (
    <div className="p-6 text-neutral-100 latex-content text-lg leading-relaxed">
      <ReactMarkdown remarkPlugins={[remarkMath]} rehypePlugins={[rehypeKatex]}>
        {question}
      </ReactMarkdown>
    </div>
  );
};
