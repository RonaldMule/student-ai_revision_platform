export interface Option {
  id: string;
  text: string;
}

export interface Question {
  id: string;
  text: string;
  options: Option[];
  correct_option_id: string;
}

export interface Quiz {
  id: string;
  title: string;
  description: string;
  question_count: number;
  questions?: Question[];
}
