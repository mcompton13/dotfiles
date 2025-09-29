#parse("File Header.java")
import org.mockito.Answers;
import org.mockito.BDDMockito;
import org.mockito.Mock;
import org.mockito.stubbing.Answer;

import static org.assertj.core.api.BDDAssertions.and; 
import static org.mockito.AdditionalAnswers.answerVoid;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.BDDMockito.*;

/**
 * The purpose of this class it to test {@link ${CLASS_NAME}}
*/
@org.testng.annotations.Test
@org.testng.annotations.Listeners(org.mockito.testng.MockitoTestNGListener.class)
public class ${NAME} {
    ${BODY}
}