import type { Metadata } from "next";
import { Explorer } from "@/components/explorer/explorer";
import { explorer } from "@/lib/explorer-copy";

export const metadata: Metadata = {
  title: explorer.meta.title,
  description: explorer.meta.description,
  robots: {

    index: false,
    follow: false,
  },
};

export default function ExplorerPage() {
  return (
    <>
      {}
      <script>{'(function(){try{if(localStorage.getItem("tuklas-explorer-theme")==="light"){document.documentElement.setAttribute("data-explorer-theme","light");}}catch(e){}})();'}</script>
      <Explorer />
    </>
  );
}
