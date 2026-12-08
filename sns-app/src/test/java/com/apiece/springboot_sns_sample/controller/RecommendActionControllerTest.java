package com.apiece.springboot_sns_sample.controller;

import com.apiece.springboot_sns_sample.config.auth.AuthUser;
import com.apiece.springboot_sns_sample.domain.recommend.RecommendAction;
import com.apiece.springboot_sns_sample.domain.recommend.RecommendActionRepository;
import com.apiece.springboot_sns_sample.domain.user.User;
import org.junit.jupiter.api.Test;
import org.springframework.core.MethodParameter;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.bind.support.WebDataBinderFactory;
import org.springframework.web.context.request.NativeWebRequest;
import org.springframework.web.method.support.HandlerMethodArgumentResolver;
import org.springframework.web.method.support.ModelAndViewContainer;
import java.util.UUID;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class RecommendActionControllerTest {
    private final RecommendActionRepository recommendActionRepository = mock(RecommendActionRepository.class);
    private final UUID eventId = UUID.randomUUID();

    private MockMvc mvc() {
        User user = User.create("reader", "");
        ReflectionTestUtils.setField(user, "id", 7L);
        return MockMvcBuilders.standaloneSetup(new RecommendActionController(recommendActionRepository))
            .setCustomArgumentResolvers(new HandlerMethodArgumentResolver() {
                public boolean supportsParameter(MethodParameter parameter) {
                    return parameter.hasParameterAnnotation(AuthUser.class);
                }
                public Object resolveArgument(MethodParameter parameter, ModelAndViewContainer container,
                        NativeWebRequest request, WebDataBinderFactory factory) { return user; }
            }).build();
    }

    @Test
    void usesLoggedInUser() throws Exception {
        mvc().perform(post("/api/v1/recommend/actions?userId=999").contentType("application/json")
            .content("{\"eventId\":\"" + eventId + "\",\"action\":\"CLICK\",\"postId\":4,\"userId\":999}"))
            .andExpect(status().isNoContent());
        verify(recommendActionRepository).record(eventId, RecommendAction.CLICK, 7L, 4L);
    }

    @Test
    void rejectsOtherActions() throws Exception {
        var mvc = mvc();
        for (String body : new String[] {
            "{\"eventId\":\"" + eventId + "\",\"action\":\"LIKE\",\"postId\":4}",
            "{\"eventId\":\"" + eventId + "\",\"action\":\"click\",\"postId\":4}"
        }) mvc.perform(post("/api/v1/recommend/actions").contentType("application/json").content(body))
                .andExpect(status().isBadRequest());
        verifyNoInteractions(recommendActionRepository);
    }
}
