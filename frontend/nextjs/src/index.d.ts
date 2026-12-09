declare module 'suyuan-ui' {
  import React from 'react';

  export interface SuyuanResearcherProps {
    apiUrl?: string;
    apiKey?: string;
    defaultPrompt?: string;
    onResultsChange?: (results: any) => void;
    theme?: any;
  }

  export const SuyuanResearcher: React.FC<SuyuanResearcherProps>;
}